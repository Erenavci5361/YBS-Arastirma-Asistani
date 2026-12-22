"""Komut satırı. Aşama 1: manuel tek konu akışı; tarama/zamanlama yok.

Kullanım:  python -m ybs_asistan <komut> [...]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import db
from .config import load_settings
from .providers import ProviderError, get_provider
from .stages import Stage, next_stage

# Her aşamanın tamamlandı sayılması için work/<run>/ altında olması gereken kanıt dosyası.
ARTIFACTS: dict[Stage, str] = {
    Stage.PLANNED: "kosu.toml",
    Stage.SEARCHED: "adaylar.json",
    Stage.SCREENED: "eleme.md",
    Stage.APPROVED: "onay.md",
    Stage.FETCHED: "kaynaklar.json",
    Stage.EXTRACTED: "metin",
    Stage.SYNTHESIZED: "sentez.md",
    Stage.AUDITED: "denetim.md",
}

VERDICT_RX = re.compile(r"^\s*Karar\s*:\s*(gecti|duzeltme|basarisiz)\s*$", re.IGNORECASE | re.MULTILINE)


def slugify(text: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜâÂ", "cgiosuCGIOSUaA")
    norm = unicodedata.normalize("NFKD", text.translate(tr)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")[:60] or "konu"


def today(tz: str) -> str:
    return datetime.now(ZoneInfo(tz)).strftime("%Y-%m-%d")


# ---------------------------------------------------------------- komutlar
def cmd_doctor(s, args) -> int:
    ok = True
    print(f"Proje kökü : {s.root}")
    print(f"Ayar dosyası: {s.source_file.name}")
    print(f"Python     : {sys.version.split()[0]}")
    try:
        ZoneInfo(s.timezone)
        print(f"Saat dilimi: {s.timezone} OK")
    except Exception as exc:  # tzdata eksik olabilir (Windows)
        ok = False
        print(f"Saat dilimi: HATA {exc} -> 'pip install tzdata'")
    try:
        prov = get_provider(s.llm)
        print(f"Sağlayıcı  : {prov.name} (ücretli çağrı: {s.llm.get('allow_paid_calls', False)})")
    except ProviderError as exc:
        ok = False
        print(f"Sağlayıcı  : HATA {exc}")
    for d in s.paths.all_dirs():
        print(f"{'var ' if d.exists() else 'YOK '} {d.relative_to(s.root) if d.is_relative_to(s.root) else d}")
    if s.paths.state_db.exists():
        with db.session(s.paths.state_db) as c:
            v = c.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
            print(f"SQLite     : şema v{v['value'] if v else '?'}")
    else:
        print("SQLite     : henüz oluşturulmadı -> 'init'")
    return 0 if ok else 1


def cmd_init(s, args) -> int:
    for d in s.paths.all_dirs():
        d.mkdir(parents=True, exist_ok=True)
    with db.session(s.paths.state_db) as c:
        db.init_db(c)
    print(f"Klasörler ve veritabanı hazır: {s.paths.state_db}")
    return 0


def _toml_deger(v) -> str:
    """TOML temel dizgi/dizi: JSON kaçışları (\\", \\\\, \\n, \\uXXXX) TOML ile uyumludur; DEL ayrıca kaçırılır."""
    return json.dumps(v, ensure_ascii=False).replace("\x7f", "\\u007f")


def _secim_kosu_toml(plan: dict) -> str:
    satirlar = [f"{k} = {_toml_deger(plan[a])}" for k, a in (
        ("baslik", "baslik"), ("slug", "slug"), ("tarih", "tarih"))]
    satirlar += [f"anahtar_tr = {_toml_deger('; '.join(plan['anahtar_tr']))}",
                 f"anahtar_en = {_toml_deger('; '.join(plan['anahtar_en']))}",
                 f"arastirma_sorusu = {_toml_deger(plan['arastirma_sorusu'])}",
                 f"konu_id = {_toml_deger(plan.get('konu_id') or '')}",
                 "# Konu seçim kaydı (new-run --secim): açılıştaki kaydın yolu, SHA-256'sı ve revizyonu.",
                 f"secim_kaydi = {_toml_deger(plan['secim_kaydi'])}",
                 f"secim_sha256 = {_toml_deger(plan['secim_sha256'])}",
                 f"secim_revizyon = {int(plan['secim_revizyon'])}",
                 "# Açılışı kim başlattı: elle (new-run --secim) veya isci_onayi (başlatıcı onayı).",
                 f"acilis = {_toml_deger(plan.get('acilis', 'elle'))}",
                 "# Bu koşuya özgü daraltmalar (sözleşmeyi gevşetemez):",
                 f"yil_araligi = {_toml_deger(plan.get('yil_araligi') or [2015, 2026])}",
                 f"dahil_olcutleri = {_toml_deger(plan['dahil'])}",
                 f"haric_olcutleri = {_toml_deger(plan['haric'])}"]
    kuram = plan.get("kuram")
    if isinstance(kuram, dict) and kuram.get("ad"):
        # Dönem planındaki dayanak kuram (sentez bu çerçeveyle kurulur; bkz. docs/akademik-yazim-rehberi.md).
        satirlar += ["", "[kuram]"] + [f"{a} = {_toml_deger(kuram[a])}" for a in
                                       ("ad", "temel_kaynaklar", "temel_onerme", "sentezde_kullanim", "arama_en") if a in kuram]
    return "\n".join(satirlar) + "\n"


def secim_acici(s):
    """konu_secimi.kosu_ac için `ac(plan) -> (run_id, work_dir)`: kosu.toml + DB koşusu (tarih kilidi altında
    çağrılır). new-run --secim ve arka plan işçisi onayı (isci --onayla) aynı açılış yolunu paylaşır."""
    import tomllib
    from . import konu_secimi as ks

    def ac(plan: dict):
        yil = (s.profile or {}).get("tarama", {}).get("guncel_yil_araligi")
        if (isinstance(yil, list) and len(yil) == 2 and all(type(x) is int for x in yil) and 1990 <= yil[0] <= yil[1]):
            plan.setdefault("yil_araligi", yil)    # güncellik önceliği (kullanıcı kararı 2026-12-23)
        work = s.paths.work / f"{plan['tarih']}_{plan['slug']}"
        kosu = work / "kosu.toml"
        with db.session(s.paths.state_db) as c:
            db.init_db(c)
            t = c.execute("SELECT id, title FROM topics WHERE slug=?", (plan["slug"],)).fetchone()
            if t and t["title"].strip().casefold() != plan["baslik"].casefold():
                raise ks.KosuCakismasi(f"'{plan['slug']}' kısa adı başka başlıklı konuya ait ({t['title']!r}); "
                                       "koşu açılmadı, kayıt değişmedi.")
            run = (c.execute("SELECT id FROM runs WHERE topic_id=? AND run_date=?", (t["id"], plan["tarih"]))
                   .fetchone() if t else None)
        if run is not None and not kosu.exists():
            # Açılış sırası kosu.toml -> DB olduğundan seçimden açılmış koşunun kosu.toml'u hep vardır. Olmaması,
            # koşunun elle açıldığını (veya dosyanın silindiğini) gösterir: seçimden üretip devralma.
            raise ks.KosuCakismasi(f"Koşu #{run['id']} DB'de var ama {work.name}/kosu.toml yok; seçime bağlı "
                                   "olduğu kanıtlanamıyor. Koşu açılmadı, kayıt değişmedi; elle incelenmeli.")
        yaz = True
        if kosu.exists():
            try:
                with kosu.open("rb") as fh:
                    mevcut = tomllib.load(fh)
            except (OSError, ValueError) as exc:          # ValueError: TOMLDecodeError ve UnicodeDecodeError
                raise ks.KosuCakismasi(f"{kosu} okunamadı ({type(exc).__name__}); koşu açılmadı.") from exc
            if mevcut.get("secim_kaydi") != plan["secim_kaydi"]:
                raise ks.KosuCakismasi(f"{work.name}/kosu.toml zaten var ve bu seçim kaydına bağlı değil (elle "
                                       "'new-run --title' ile açılmış olabilir). Koşu açılmadı, kayıt değişmedi.")
            if mevcut.get("secim_sha256") == plan["secim_sha256"]:
                yaz = False                  # yarıda kalan önceki deneme: aynı kayıttan yazılmış
                plan["acilis_kaynagi"] = mevcut.get("acilis", "elle")
                if plan["acilis_kaynagi"] == "isci_onayi" and plan.get("acilis") != "isci_onayi":
                    raise ks.KosuCakismasi(f"{work.name}: işçi onayıyla başlayan açılış yarım kalmış. Elle "
                                           "tamamlanmadı (işçi yetkisi kaybolmasın); başlatıcıdan aynı onayı "
                                           f"yeniden verin: 'isci --onayla --tarih {plan['tarih']} ...'.")
            elif run is not None:
                raise ks.KosuCakismasi(f"Koşu #{run['id']} açık, ancak kosu.toml seçim kaydının başka bir "
                                       "revizyonuna bağlı; elle incelenmeli. Kayıt değişmedi.")
        if yaz:                              # DB'de koşu yokken: ilk yazım veya bayat (yarım) denemenin yenilenmesi
            work.mkdir(parents=True, exist_ok=True)
            tmp = kosu.with_name(".kosu.toml.tmp")
            tmp.write_text(_secim_kosu_toml(plan), encoding="utf-8", newline="\n")
            os.replace(tmp, kosu)
            plan["acilis_kaynagi"] = plan.get("acilis", "elle")
        with db.session(s.paths.state_db) as c:
            tid = db.upsert_topic(c, plan["slug"], plan["baslik"], "; ".join(plan["anahtar_tr"]),
                                  "; ".join(plan["anahtar_en"]))
            rid = db.create_run(c, tid, plan["tarih"], work)
            if c.execute("SELECT stage FROM runs WHERE id=?", (rid,)).fetchone()["stage"] is None:
                db.complete_stage(c, rid, Stage.PLANNED,
                                  f"kosu.toml seçim kaydından oluşturuldu ({plan['secim_kaydi']}, "
                                  f"sha256 {plan['secim_sha256'][:12]}…)")
        return rid, work

    return ac


def _new_run_secim(s, args) -> int:
    """new-run --secim <tarih>: başlık, slug, anahtar sözcükler, soru ve tarih seçim kaydından gelir."""
    import sqlite3
    from . import konu_secimi as ks
    tarih = args.secim
    fazla = [ad for ad, v in (("--title", args.title), ("--slug", args.slug), ("--kw-tr", args.kw_tr),
                              ("--kw-en", args.kw_en)) if v]
    if fazla:
        print(f"--secim ile {', '.join(fazla)} verilemez: bu alanlar seçim kaydından alınır. Koşu açılmadı.")
        return 1
    if args.date and args.date != tarih:
        print(f"--date ({args.date}) seçim tarihiyle ({tarih}) aynı olmalı; koşu açılmadı.")
        return 1
    ac = secim_acici(s)
    try:
        kayit, bag, yeni = ks.kosu_ac(s, tarih, ac)
    except ks.GorunumHatasi as exc:
        bag = exc.kayit["kosu"]
        print(f"Koşu #{bag['run_id']} açıldı ve seçim kaydı JSON'da bağlandı; Markdown görünümü GÜNCELLENEMEDİ "
              f"({exc}). 'python -m ybs_asistan.konu_secimi goster --tarih {tarih}' görünümü yeniler.")
        return 2
    except ks.KosuCakismasi as exc:
        print(exc)
        return 2
    except ks.SecimHatasi as exc:
        print(exc)
        return 1
    except (sqlite3.Error, OSError) as exc:
        print(f"Koşu açılamadı ({type(exc).__name__}: {exc}). Seçim kaydı bağlanmadı; hata giderilince aynı komut "
              "kaldığı yerden sürer.")
        return 1
    if not yeni:
        with db.session(s.paths.state_db) as c:
            db.init_db(c)
            var = c.execute("SELECT id FROM runs WHERE id=?", (bag["run_id"],)).fetchone()
        if var is None:
            print(f"Seçim kaydı koşu #{bag['run_id']}'e bağlı, ancak bu koşu veritabanında yok; elle incelenmeli. "
                  "Yeni koşu açılmadı.")
            return 1
        print(f"{tarih} seçimi zaten koşu #{bag['run_id']} ile açılmış ({bag['work_dir']}); ikinci koşu açılmadı.")
        return 0
    print(f"Koşu #{bag['run_id']} hazır: {s.root / bag['work_dir']}")
    print(f"Konu      : {kayit['secim']['baslik']}")
    print(f"Seçim     : {bag['kayit_sha256'][:12]}… (revizyon {bag['kayit_revizyon']}); kayıt koşuya bağlandı ve "
          "kilitlendi.")
    print("Sonraki adım: docs/manuel-akis.md -> Adım 2 (aday toplama), sonra 'advance'.")
    return 0


def cmd_new_run(s, args) -> int:
    if args.secim:
        return _new_run_secim(s, args)
    if not args.title:
        print("new-run: --title veya --secim YYYY-MM-DD gerekli.")
        return 1
    run_date = args.date or today(s.timezone)
    from . import konu_secimi as ks
    try:
        # Seçimden açılış (new-run --secim / isci --onayla) ile aynı tarih kilidi: çakışma kontrolü ile DB yazımı
        # arasına elle açılan koşu giremez.
        with ks.tarih_kilidi(s, run_date):
            return _new_run_elle(s, args, run_date)
    except ks.SecimHatasi as exc:
        print(f"{exc} Koşu açılmadı.")
        return 1


def _new_run_elle(s, args, run_date: str) -> int:
    slug = args.slug or slugify(args.title)
    work = s.paths.work / f"{run_date}_{slug}"
    work.mkdir(parents=True, exist_ok=True)
    kosu = work / "kosu.toml"
    if kosu.exists():
        try:
            secime_bagli = "secim_kaydi" in kosu.read_text(encoding="utf-8")
        except (OSError, ValueError):
            secime_bagli = True
        if secime_bagli:
            # Seçimden (elle --secim veya işçi onayı) başlamış, belki yarım kalmış açılış: elle devralınmaz.
            print(f"{work.name}/kosu.toml bir konu seçim kaydına bağlı (seçimden açılış başlamış). Elle koşu "
                  f"açılmadı. Açılış işçi onayıyla başladıysa başlatıcıdan aynı onayı yeniden verin; elle "
                  f"başladıysa 'new-run --secim {run_date}' ile sürdürün.")
            return 2
    else:
        kosu.write_text(
            f'baslik = "{args.title}"\nslug = "{slug}"\ntarih = "{run_date}"\n'
            f'anahtar_tr = "{args.kw_tr}"\nanahtar_en = "{args.kw_en}"\n'
            '# Bu koşuya özgü daraltmalar (sözleşmeyi gevşetemez):\nyil_araligi = [2015, 2026]\n'
            'dahil_olcutleri = []\nharic_olcutleri = []\n',
            encoding="utf-8",
        )
    with db.session(s.paths.state_db) as c:
        db.init_db(c)
        tid = db.upsert_topic(c, slug, args.title, args.kw_tr, args.kw_en)
        rid = db.create_run(c, tid, run_date, work)
        row = c.execute("SELECT stage FROM runs WHERE id=?", (rid,)).fetchone()
        if row["stage"] is None:
            db.complete_stage(c, rid, Stage.PLANNED, "kosu.toml oluşturuldu")
    print(f"Koşu #{rid} hazır: {work}")
    print("Sonraki adım: docs/manuel-akis.md -> Adım 2 (aday toplama), sonra 'advance'.")
    return 0


def _run_row(c, run_id):
    row = c.execute(
        "SELECT r.*, t.slug, t.title FROM runs r JOIN topics t ON t.id=r.topic_id WHERE r.id=?", (run_id,)
    ).fetchone()
    if row is None:
        raise SystemExit(f"Koşu bulunamadı: {run_id}")
    return row


def _print_access_sync(res, run_id) -> None:
    for code, old, new in res.changed:
        print(f"  #{run_id} {code}: sentez erişimi {old or '-'} -> {new or '- (pakette yok/hariç)'}")
    for code in res.unknown:
        print(f"  UYARI #{run_id} {code}: pakette dahil, sources tablosunda yok (eklenmedi).")


def _sync_access(c, run, path: Path | None = None, strict: bool = False, sha256: str | None = None):
    """Paket -> sources.synthesis_access_level (commit çağıranın başarısına bağlı). (ok, sonuç|None) döndürür.
    Paket biçiminde değilse: strict=False uyarır ve sürer, strict=True durur. Kurala aykırı girdi varsa hiçbir
    şey yazılmaz ve ok=False (aşama/yayın yapılmaz)."""
    path = path or Path(run["work_dir"]) / "kaynaklar.json"
    try:
        return True, db.sync_synthesis_access(c, run["id"], path, expected_sha256=sha256)
    except db.PackageFormatError as exc:
        print(f"{'HATA' if strict else 'UYARI'}: sentez erişim düzeyi eşitlenmedi ({exc}).")
        return not strict, None
    except ValueError as exc:
        print(f"Sentez paketi geçersiz; DB değiştirilmedi: {exc}")
        return False, None


def cmd_sync_access(s, args) -> int:
    """Ağsız, idempotent geri doldurma: her koşunun sentez paketindeki (doğrulanmış denetim manifesti varsa onun
    paketi, yoksa work/<koşu>/kaynaklar.json) 'erisim_duzeyi' değerini sources.synthesis_access_level'e yazar.
    access_level (keşif/assess anındaki erişilebilirlik) değişmez. --kuru salt okunur bağlantıyla çalışır."""
    if not s.paths.state_db.exists():
        print("Veritabanı yok. Önce: python -m ybs_asistan init")
        return 1
    errors = total = 0
    c = db.connect(s.paths.state_db, read_only=args.kuru)
    try:
        ids = args.run_ids or [r["id"] for r in c.execute("SELECT id FROM runs ORDER BY id")]
        for rid in ids:
            run = c.execute("SELECT id, work_dir FROM runs WHERE id=?", (rid,)).fetchone()
            if run is None:
                print(f"#{rid}: koşu bulunamadı.")
                errors += 1
                continue
            try:
                path, sha, label = db.synthesis_package_path(Path(run["work_dir"]))
                res = db.sync_synthesis_access(c, rid, path, dry_run=args.kuru, expected_sha256=sha)
            except db.PackageFormatError as exc:
                print(f"#{rid}: atlandı ({exc})")
                continue
            except ValueError as exc:
                print(f"#{rid}: HATA, yazılmadı: {exc}")
                errors += 1
                continue
            _print_access_sync(res, rid)
            total += len(res.changed)
            print(f"#{rid}: {len(res.changed)} değişiklik, {res.unchanged} aynı"
                  + (f", {len(res.unknown)} eşleşmeyen" if res.unknown else "") + f" · kaynak: {label} ({path})")
        if not args.kuru:
            c.commit()
    finally:
        c.close()
    print(("Kuru çalıştırma: hiçbir şey yazılmadı. " if args.kuru else "") + f"Toplam değişiklik: {total}")
    return 1 if errors else 0


def cmd_status(s, args) -> int:
    if not s.paths.state_db.exists():
        print("Veritabanı yok. Önce: python -m ybs_asistan init")
        return 0
    with db.session(s.paths.state_db) as c:
        rows = c.execute(
            "SELECT r.id, r.run_date, r.status, r.stage, t.title FROM runs r "
            "JOIN topics t ON t.id=r.topic_id ORDER BY r.run_date DESC, r.id DESC LIMIT 30"
        ).fetchall()
    if not rows:
        print("Kayıtlı koşu yok.")
    for r in rows:
        nxt = next_stage(Stage(r["stage"]) if r["stage"] else None)
        print(f"#{r['id']:<3} {r['run_date']}  {r['status']:<14} son={r['stage'] or '-':<14} "
              f"sıradaki={nxt or '-':<14} {r['title']}")
    return 0


def cmd_resume(s, args) -> int:
    """Kaçırılan/yarım işleri listeler. Aşama 1'de hiçbir şeyi kendiliğinden çalıştırmaz."""
    if not s.paths.state_db.exists():
        print("Bekleyen iş yok (veritabanı yok).")
        return 0
    with db.session(s.paths.state_db) as c:
        rows = db.unfinished_runs(c)
    if not rows:
        print("Bekleyen iş yok.")  # boş döngü filtresi: yapılacak gerçek iş yoksa dur
        return 0
    for r in rows:
        nxt = next_stage(Stage(r["stage"]) if r["stage"] else None)
        print(f"#{r['id']} {r['run_date']} [{r['status']}] {r['title']} -> sıradaki aşama: {nxt}")
        if r["error"]:
            print(f"    son hata: {r['error']}")
    return 0


def _audit_gate(path: Path):
    """advance(audited) ve publish için ortak denetim doğrulaması: rapor biçimi (check_audit_report) VE
    raporun mevcut sentez/kaynak paketine hash ile bağlı olması (check_audit_binding). İkisi ayrı koşuldur."""
    from .audit_export import AuditReportCheck, check_audit_report, verify_audit_binding
    try:
        text = path.read_bytes().decode("utf-8")
    except FileNotFoundError:
        return AuditReportCheck(None, False, [f"Denetim raporu yok: {path.name}"])
    except (OSError, UnicodeDecodeError) as exc:
        return AuditReportCheck(None, False, [f"Denetim raporu okunamadı: {exc.__class__.__name__}"])
    chk = check_audit_report(text)
    binding, man_bytes = verify_audit_binding(path.parent, text)
    if binding:
        chk.errors.extend(binding)
        chk.ok = False
    else:                                            # bağ geçti: yayın bu manifest baytlarından karar verir
        chk.manifest_bytes = man_bytes
    return chk


def cmd_advance(s, args) -> int:
    stage = Stage(args.stage)
    if stage is Stage.APPROVED:
        print("Onay aşaması yalnız 'approve' komutuyla geçilir.")
        return 2
    if stage is Stage.PUBLISHED:
        print("Bu aşama için 'publish' komutunu kullanın.")
        return 2
    if stage is Stage.WIKI_INGESTED:
        print("Bu aşama için 'ingest' komutunu kullanın.")
        return 2
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, args.run_id)
        artifact = Path(run["work_dir"]) / ARTIFACTS[stage]
        if not artifact.exists() or (artifact.is_dir() and not any(artifact.iterdir())):
            print(f"Eksik kanıt dosyası: {artifact}")
            return 1
        if stage is Stage.AUDITED:
            chk = _audit_gate(artifact)
            if not chk.ok:
                print("denetim.md doğrulanamadı; aşama/DB değiştirilmedi:")
                for e in chk.errors:
                    print(f"  - {e}")
                return 1
            verdict = chk.verdict
            rnd = c.execute("SELECT COUNT(*) n FROM audits WHERE run_id=?", (run["id"],)).fetchone()["n"] + 1
            c.execute("INSERT INTO audits(run_id, round, verdict, report_path, at) VALUES (?,?,?,?,?)",
                      (run["id"], rnd, verdict, str(artifact), db.now_iso()))
            if verdict != "gecti":
                max_rounds = s.raw.get("budget", {}).get("max_revision_rounds", 2)
                if verdict == "basarisiz" or rnd > max_rounds:
                    db.fail_run(c, run["id"], stage, f"Denetim: {verdict} (tur {rnd})")
                    print(f"Koşu başarısız işaretlendi (denetim: {verdict}, tur {rnd}). İnsan incelemesi gerekli.")
                else:
                    db.log_stage(c, run["id"], stage, "revision_requested", f"tur {rnd}")
                    print(f"Denetim: düzeltme (tur {rnd}). sentez.md düzeltilip yeni denetim yapılmalı.")
                return 1
        synced = None
        if stage in (Stage.FETCHED, Stage.EXTRACTED):
            ok, synced = _sync_access(c, run)
            if not ok:
                return 1
        try:
            db.complete_stage(c, run["id"], stage, args.note)
        except ValueError as exc:
            c.rollback()                             # aşama geçmediyse erişim eşitlemesi de kalıcı olmaz
            print(exc)
            return 1
    if synced is not None:
        _print_access_sync(synced, run["id"])
    print(f"Koşu #{args.run_id}: '{stage}' tamamlandı.")
    return 0


def cmd_approve(s, args) -> int:
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, args.run_id)
        onay = Path(run["work_dir"]) / "onay.md"
        if not onay.exists():
            print(f"Önce {onay} dosyasını yazın: onaylanan kaynak listesi ve onaylayan notu.")
            return 1
        try:
            db.complete_stage(c, run["id"], Stage.APPROVED, args.note or "insan onayı")
        except ValueError as exc:
            print(exc)
            return 1
    print(f"Koşu #{args.run_id}: eleme listesi onaylandı.")
    return 0


def next_report_dir(base: Path) -> Path:
    """Yayın klasörü: ilk yayın base/, sonrakiler base/surum-N/. Var olan rapor hiçbir zaman üzerine yazılmaz."""
    if not (base / "rapor.md").exists():
        return base
    n = 2
    while (base / f"surum-{n}" / "rapor.md").exists() or (base / f"surum-{n}").exists():
        n += 1
    return base / f"surum-{n}"


def _stage_and_publish(reports: Path, out: Path, work: Path, ek_bytes: bytes | None, ek_name: str) -> None:
    """Tüm yayın dosyalarını önce reports/ kökündeki gizli geçici klasöre yazar, sonra tek os.rename ile
    nihai klasöre taşır. Geçici klasör panelin taradığı reports/<tarih>/<slug>/ derinliğinde değildir;
    hata olursa silinir ve nihai klasör hiç oluşmaz (yarım rapor görünmez). Hata OSError olarak yükselir."""
    import os
    import uuid
    created_root = not reports.exists()
    reports.mkdir(parents=True, exist_ok=True)
    tmp = reports / f".yayin-yarim-{uuid.uuid4().hex[:8]}"
    tmp.mkdir()
    made: list[Path] = []                            # bu çağrıda oluşturulan üst klasörler (hata olursa geri alınır)
    try:
        for src, name in ((work / "sentez.md", "rapor.md"), (work / "denetim.md", "denetim.md")):
            shutil.copy2(src, tmp / name)
        for extra in ("kaynak_tablosu.md",):
            if (work / extra).exists():
                shutil.copy2(work / extra, tmp / extra)
        if ek_bytes is not None:                     # doğrulanan baytlar, sabit hedef ad
            with (tmp / ek_name).open("xb") as fh:
                fh.write(ek_bytes)
        for p in reversed([p for p in out.parents if p.is_relative_to(reports) and p != reports]):
            if not p.exists():
                p.mkdir()
                made.append(p)
        if out.exists():                             # next_report_dir rapor.md içeren klasörü döndürmez;
            out.rmdir()                              # boş kalıntı kaldırılır, dolu ise OSError (dokunulmaz)
        os.rename(tmp, out)                          # nihai yayın tek adımda görünür olur
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        for p in reversed(made):
            try:
                p.rmdir()
            except OSError:
                pass
        if created_root:
            try:
                reports.rmdir()
            except OSError:
                pass
        raise


def cmd_publish(s, args) -> int:
    import sqlite3
    with db.session(s.paths.state_db) as c:
        try:                                         # yayınlar sıralanır: aşama kontrolü yazma kilidi altında
            c.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as exc:
            print(f"Veritabanı meşgul ({exc}); başka bir yazma/yayın sürüyor olabilir. Yayın yapılmadı.")
            return 1
        run = _run_row(c, args.run_id)
        if run["stage"] != Stage.AUDITED:
            print(f"Yayın için son aşama 'audited' olmalı (şu an: {run['stage']}).")
            return 1
        last = c.execute("SELECT verdict FROM audits WHERE run_id=? ORDER BY round DESC LIMIT 1",
                         (run["id"],)).fetchone()
        if not last or last["verdict"] != "gecti":
            print("Son denetim kararı 'gecti' değil; yayın yapılmaz.")
            return 1
        work = Path(run["work_dir"])
        chk = _audit_gate(work / "denetim.md")      # yayın anındaki dosya yeniden doğrulanır
        if not chk.ok or chk.verdict != "gecti":
            print("denetim.md yayın için geçerli bir 'gecti' raporu değil; yayın yapılmadı:")
            for e in chk.errors or [f"karar: {chk.verdict}"]:
                print(f"  - {e}")
            return 1
        from .audit_export import PUBLISHED_ATTACHMENT, AuditBlocked, read_bound_attachment
        try:                                         # yayın dosyalarından önce: oku + doğrula
            ek_bytes = read_bound_attachment(work, chk.manifest_bytes)  # kapıda doğrulanan manifestten
        except AuditBlocked as exc:
            print(f"Süreç eki doğrulanamadı; yayın yapılmadı: {exc}")
            return 1
        # sentez erişim düzeyi, kapıda hash ile doğrulanan (denetlenen) paketten eşitlenir
        man = json.loads(chk.manifest_bytes.decode("utf-8"))
        ok, synced = _sync_access(c, run, Path(man["paket_klasoru"]) / "kaynaklar.json", strict=True,
                                  sha256=man["kaynaklar_json_sha256"])   # aynı baytlar hem hash hem ayrıştırma
        if not ok:
            print("Yayın yapılmadı.")
            return 1
        out = next_report_dir(s.paths.reports / run["run_date"] / run["slug"])
        try:
            _stage_and_publish(s.paths.reports, out, work, ek_bytes, PUBLISHED_ATTACHMENT)
        except OSError as exc:
            c.rollback()                             # yayın olmadıysa erişim eşitlemesi de kalıcı olmaz
            print(f"Yayın dosyaları yazılamadı ({exc.__class__.__name__}: {exc}); yayın yapılmadı, "
                  "aşama değişmedi.")
            return 1
        db.complete_stage(c, run["id"], Stage.PUBLISHED, str(out))
    _print_access_sync(synced, run["id"])
    print(f"Rapor yayımlandı: {out}")
    return 0


def cmd_ingest(s, args) -> int:
    """Arşivci: yayımlanan raporu wiki/ dizinine bağlar; başarılıysa 'wiki_ingested'. Tekrar çalıştırma idempotent."""
    from .ingest import IngestError, ingest
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, args.run_id)
        try:
            res = ingest(conn=c, settings=s, run=run)
        except IngestError as exc:
            print(f"Wiki'ye işlenmedi: {exc}")
            return 1
        for line in res.checks:
            print(f"  ✓ {line}")
        print(f"Kayıt: {res.entry} ({'yazıldı' if res.entry_changed else 'değişmedi'}); "
              f"dizin: {res.index} ({'güncellendi' if res.index_changed else 'değişmedi'})")
        if run["stage"] == Stage.PUBLISHED:
            db.complete_stage(c, run["id"], Stage.WIKI_INGESTED, str(res.entry))
            print(f"Koşu #{args.run_id}: 'wiki_ingested' tamamlandı.")
        else:
            if res.entry_changed or res.index_changed:   # revizyonun wiki'ye bağlanması motor kaydına işlenir
                from .revision import INGEST_EVENT
                db.log_stage(c, run["id"], Stage.WIKI_INGESTED, INGEST_EVENT, f"{res.entry} -> {res.report}")
                print(f"Koşu #{args.run_id}: wiki kaydı en yeni yayına bağlandı (kayıt: {INGEST_EVENT}).")
            print(f"Koşu #{args.run_id} zaten 'wiki_ingested'; aşama değiştirilmedi.")
    return 0


def cmd_publish_revision(s, args) -> int:
    """Tamamlanmış koşuya denetimli yeni rapor sürümü (reports/<tarih>/<slug>/surum-N/). Koşu yeniden açılmaz."""
    from .revision import RevisionError, publish_revision
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, args.run_id)
        try:
            res = publish_revision(conn=c, settings=s, run=run, draft=Path(args.taslak), packet=Path(args.denetim))
        except RevisionError as exc:
            print(f"Revizyon yayımlanmadı: {exc}")
            return 1
        for line in res.checks:
            print(f"  ✓ {line}")
    if res.created or res.adopted:
        print(f"Revizyon yayımlandı (sürüm {res.surum}): {res.out}")
        print(f"Sonraki adım: python -m ybs_asistan ingest {args.run_id}")
    else:
        print(f"Değişmedi: paket zaten sürüm {res.surum} olarak yayımlı ({res.out}); yeni sürüm üretilmedi.")
    return 0


def cmd_reopen(s, args) -> int:
    """İnsan onayı verilmeden önce eleme/tarama aşamasını yeniden açar. Onaylanmış koşu geri açılmaz."""
    target = Stage(args.to)
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, args.run_id)
        try:
            db.reopen_run(c, run["id"], target, args.reason)
        except ValueError as exc:
            print(exc)
            return 1
    print(f"Koşu #{args.run_id}: son tamamlanan aşama '{target}' olarak geri açıldı. Gerekçe kaydedildi.")
    return 0


def cmd_set_title(s, args) -> int:
    """Koşunun DB'deki konu başlığını gerekçeyle günceller; dosya, aşama ve kimlik değişmez."""
    with db.session(s.paths.state_db) as c:
        try:
            old = db.set_run_title(c, args.run_id, args.title, args.reason)
        except ValueError as exc:
            print(exc)
            return 1
    print(f"Koşu #{args.run_id} başlığı güncellendi: {old!r} -> {args.title.strip()!r}. Gerekçe kaydedildi.")
    print("kosu.toml, yayımlanmış rapor ve paketler değiştirilmedi.")
    return 0


def cmd_iceaktar_kontrol(s, args) -> int:
    """Salt okunur: iceaktarim/ altındaki WoS/Scopus dosyalarını okur, künye sayısını ve klasör yerleşimini bildirir."""
    from .discovery import iceaktar
    kok = s.root / "iceaktarim"
    dosyalar = [Path(args.dosya)] if args.dosya else sorted(
        f for f in kok.rglob("*") if f.is_file() and f.suffix.lower() in (".ris", ".bib", ".csv", ".txt"))
    if not dosyalar:
        print("iceaktarim/ altında dışa aktarma dosyası yok. Rehber: docs/wos-scopus-rehberi.md")
        return 1
    kod = 0
    for f in dosyalar:
        f = f if f.is_absolute() else (Path.cwd() / f)
        try:
            rel = f.resolve().relative_to(kok.resolve()).parts
        except ValueError:
            print(f"✗ {f}: iceaktarim/ klasörünün dışında; okunmaz.")
            kod = 1
            continue
        yer = "✓ yer doğru" if len(rel) == 3 and rel[1] in ("wos", "scopus") else               "✗ yer yanlış: iceaktarim/<konu klasörü>/wos/ veya .../scopus/ içine koyun"
        try:
            o = iceaktar.oku(f)
        except iceaktar.IceaktarmaHatasi as exc:
            print(f"✗ {'/'.join(rel)}: {exc}")
            kod = 1
            continue
        print(f"{'/'.join(rel)} · {o['bicim']} · {len(o['kayitlar'])} kayıt · {o['doi_sayisi']} DOI · yıl "
              f"{o['yil_araligi'] or 'yok'} · {yer}")
        if not yer.startswith("✓"):
            kod = 1
    print("Not: dosyadan yalnız künye okunur; özetler DOI ile OpenAlex'ten alınır. Dosyalar Git'e girmez.")
    return kod


def cmd_cancel_run(s, args) -> int:
    """Koşuyu kullanıcı kararıyla iptal eder (silmez): work/, raw/ ve aşama geçmişi korunur."""
    with db.session(s.paths.state_db) as c:
        try:
            db.cancel_run(c, args.run_id, args.reason)
        except ValueError as exc:
            print(exc)
            return 1
    print(f"Koşu #{args.run_id} kullanıcı kararıyla iptal edildi (status=failed). Dosyalar silinmedi.")
    return 0


def _work_of(s, run_id):
    with db.session(s.paths.state_db) as c:
        run = _run_row(c, run_id)
    return run, Path(run["work_dir"])


def cmd_discover(s, args) -> int:
    """Gerçek ağ çağrısı: OpenAlex + Crossref arama (ücretsiz uç noktalar). Ücretli servis yok."""
    from .discovery import collect, render
    run, work = _work_of(s, args.run_id)
    if run["stage"] != Stage.PLANNED:
        print(f"discover yalnız 'planned' aşamasında çalışır (şu an: {run['stage']}).")
        return 1
    if not (work / "sorgular.toml").exists():
        print(f"Eksik: {work / 'sorgular.toml'}")
        return 1
    only = getattr(args, "sorgu", None)
    try:  # bilinmeyen kimlik: ağ çağrısı ve dosya yazımından önce red
        collect.validate_only(collect.load_queries(work), only)
    except ValueError as exc:
        print(exc)
        return 1
    sc = s.raw.get("search", {})
    log = collect.discover(work, s.paths.raw, run["run_date"], s.timezone, sc, sc.get("polite_contact_email", ""),
                           force=args.force, only=only)
    render.render_scan_log(work)
    print(f"Yeni istek: {log['istek_sayisi']} · önbellek: {log['onbellekten']} · tekil: {log['tekil_kayit']} · havuz: {log['havuza_alinan']} · hata: {len(log['hatalar'])}")
    for h in log["hatalar"]:
        print("  HATA", h)
    if only is not None:
        # Seçilen sorgu başarısızsa önbellekten dolan havuz başarı sayılmaz; tarama kaydı yukarıda yazıldı.
        sel = next((e for e in log["sorgular"] if e["id"] == only), None)
        if sel is None or sel.get("hata"):
            print(f"Seçilen sorgu {only} tamamlanmadı: {sel.get('hata') if sel else 'kayıt yok'}")
            return 1
    return 0 if log["havuza_alinan"] else 1


def cmd_enrich(s, args) -> int:
    """Crossref DOI doğrulaması + DOAJ hakem beyanı + OA bağlantı kontrolü."""
    from .discovery import collect, render
    run, work = _work_of(s, args.run_id)
    sc = s.raw.get("search", {})
    ids = {x.strip() for x in args.ids.split(",") if x.strip()} if args.ids else None
    cands = collect.enrich(work, s.paths.raw, run["run_date"], s.timezone, sc.get("polite_contact_email", ""),
                           force=args.force, ids=ids)
    render.render_scan_log(work)
    render.render_candidates(work)
    with db.session(s.paths.state_db) as c:
        db.sync_candidates(c, run["id"], cands)
    print(f"{len(ids) if ids is not None else len(cands)} aday doğrulandı/zenginleştirildi -> {work / 'adaylar.md'}")
    return 0


def cmd_check_pages(s, args) -> int:
    """Makale sayfası eşleşmesi, yasal OA tam metin ve dergi hakem politikası sayfası kontrolü (ağ erişimi)."""
    from .discovery import pages
    run, work = _work_of(s, args.run_id)
    ids = {x.strip() for x in args.ids.split(",") if x.strip()}
    sk = pages.check_pages(work, s.paths.raw, run["run_date"], s.timezone, ids, force=args.force,
                           locations=args.konumlar)
    st = sk["son_calisma"]
    print(f"{st['aday']} aday · yeni istek {st['istek']} · önbellek {st['onbellek']} -> {work / 'sayfa_kontrol.json'}")
    return 0


def cmd_assess(s, args) -> int:
    """Ağsız: kaynak türü, hakem kontrolü, erişim ve kural tabanlı karar önerisi -> degerlendirme.json."""
    from collections import Counter
    from .discovery import assess
    run, work = _work_of(s, args.run_id)
    if not (work / "uygunluk.json").exists():
        print(f"Eksik: {work / 'uygunluk.json'} (eleyicinin uygunluk değerlendirmesi)")
        return 1
    d = assess.apply(work, s.paths.raw)   # PDF kimliği fetch-extract ile aynı kuralla, raw/'dan
    print("Öneri:", dict(Counter(v["oneri"] for v in d.values())), "->", work / "degerlendirme.json")
    return 0


def cmd_render(s, args) -> int:
    """eleme.json (eleyicinin kararları) ile aday listesini ve eleme.md'yi yeniden üret, DB'ye yansıt."""
    import json as _json
    from .discovery import render
    run, work = _work_of(s, args.run_id)
    render.render_scan_log(work)
    render.render_candidates(work)
    cands = _json.loads((work / "adaylar.json").read_text(encoding="utf-8"))
    eleme = {}
    if (work / "eleme.json").exists():
        eleme = {e["aday_no"]: e for e in _json.loads((work / "eleme.json").read_text(encoding="utf-8"))}
        missing = [c["aday_no"] for c in cands if c["aday_no"] not in eleme]
        if missing:
            print(f"Uyarı: eleme kararı olmayan adaylar: {', '.join(missing)}")
        bad = [k for k, e in eleme.items() if e.get("karar") not in ("dahil", "haric", "insana_sor") or not e.get("gerekce")]
        if bad:
            print(f"HATA: geçersiz karar veya gerekçesiz kayıt: {', '.join(bad)}")
            return 1
        render.render_screening(work)
        if (work / "degerlendirme.json").exists():
            render.render_review(work)
    with db.session(s.paths.state_db) as c:
        db.sync_candidates(c, run["id"], cands, eleme)
    print(f"Güncellendi: {work / 'adaylar.md'}")
    return 0


def cmd_budget(s, args) -> int:
    """Salt okunur bütçe özeti (UTC gün/ay). Veritabanını yalnız okuma kipinde açar, göç yapmaz, anahtar okumaz."""
    import sqlite3 as _sqlite3
    from . import budget
    if not s.paths.state_db.exists():
        print("Veritabanı yok; çağrı defteri boş.")
        return 0
    conn = db.connect(s.paths.state_db, read_only=True)
    try:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='llm_calls'").fetchone():
            print("Çağrı defteri yok: veritabanı henüz v3'e göç ettirilmedi (ilk 'ybs init' veya 'new-run' ekler). "
                  "Ücretli çağrı yapılmadı.")
            return 0
        try:
            sm = budget.summary(conn, s.raw)
        except budget.BudgetError as exc:
            print(f"Bütçe ayarı geçersiz: {exc}")
            return 1
    except _sqlite3.Error as exc:
        print(f"Veritabanı okunamadı: {exc}")
        return 1
    finally:
        conn.close()
    f = budget.fmt
    lim = sm["limitler"]
    print(f"Ücretli çağrı izni (allow_paid_calls): {'açık' if sm['allow_paid_calls'] else 'kapalı'}")
    print(f"Limitler: araştırma başına {f(lim['run'])} · günlük {f(lim['day'])} · aylık {f(lim['month'])}")
    for key, label, period in (("gun", "Bugün (UTC)", sm["utc_gun"]), ("ay", "Bu ay (UTC)", sm["utc_ay"])):
        d = sm[key]
        print(f"{label} {period}: harcanan {f(d['harcanan'])} · açık/tutulan {f(d['acik_ve_tutulan'])} · "
              f"kalan {f(d['kalan'])}")
        for st_, v in sorted(d["durumlar"].items()):
            print(f"    {st_}: {v['adet']} çağrı, düşülen {f(v['dusulen'])}")
    if sm["dikkat"]:
        print("Dikkat gerektiren çağrılar (rezerve / başarısız / maliyeti belirsiz):")
        for r in sm["dikkat"]:
            print(f"    #{r['id']} koşu {r['run_id']} {r['provider']}/{r['model']} [{r['status']}] {r['created_at']} "
                  f"tahmini {f(r['estimated_max_micro_usd'])} gerçek {f(r['actual_micro_usd'])}")
    else:
        print("Dikkat gerektiren çağrı yok.")
    return 0


def cmd_verify_raw(s, args) -> int:
    """tarama_kaydi.json'daki her ham dosyanın SHA-256 değerini yeniden hesaplar."""
    import json as _json
    from . import rawstore
    bad = checked = 0
    for log_file in s.paths.work.glob("*/tarama_kaydi.json"):
        log = _json.loads(log_file.read_text(encoding="utf-8"))
        entries = [(q["raw_path"], q["raw_sha256"]) for q in log["sorgular"] if q.get("raw_path")]
        for p, h in entries:
            checked += 1
            if not rawstore.verify(Path(p), h):
                bad += 1
                print(f"BOZUK/EKSİK: {p}")
    adaylar = list(s.paths.work.glob("*/adaylar.json"))
    for f in adaylar:
        for c in _json.loads(f.read_text(encoding="utf-8")):
            cr = (c.get("dogrulama") or {}).get("crossref") or {}
            if cr.get("raw_path"):
                checked += 1
                if not rawstore.verify(Path(cr["raw_path"]), cr["raw_sha256"]):
                    bad += 1
                    print(f"BOZUK/EKSİK: {cr['raw_path']}")
    print(f"Ham dosya bütünlüğü: {checked} kontrol, {bad} sorun.")
    return 1 if bad else 0


def cmd_synthesis_preview(s, args) -> int:
    """Ağsız sentez paketi önizlemesi: sağlayıcı/DB/anahtar yok, dosya yazmaz, kaynak metni dökmez."""
    from .synthesis import PacketError, build_synthesis_task
    run_dir = _work_run_dir(s, args.run_dir)
    if run_dir is None:
        return 2
    try:
        pk = build_synthesis_task(run_dir)
    except PacketError as exc:
        print(f"Paket hatası: {exc}")
        return 1
    print(f"Sentez paketi önizlemesi (ağsız, dosya yazılmadı): {run_dir.name}")
    print(f"{'Kimlik':<7} {'Erişim':<15} {'Durum':<26} {'Karakter':>9}")
    for src in pk.sources.values():
        print(f"{src.id:<7} {src.access:<15} {src.durum:<26} {src.chars:>9}")
    print(f"Dışlanan: {', '.join(pk.excluded) or '-'}")
    print(f"Kaynak metni toplamı: {sum(x.chars for x in pk.sources.values())} karakter · "
          f"sistem: {len(pk.task.system)} · kullanıcı istemi: {len(pk.task.user)} · "
          f"toplam: {len(pk.task.system) + len(pk.task.user)} karakter")
    print(f"Hedef çıktı: {pk.task.output_path.name} (yazılmadı). Token tahmini yapılmaz; sağlayıcı çağrılmadı.")
    return 0


def _work_run_dir(s, value: str) -> Path | None:
    work = s.paths.work.resolve()
    cand = Path(value)
    run_dir = (cand if cand.is_absolute() else work / cand).resolve()
    if not run_dir.is_relative_to(work) or run_dir == work or not run_dir.is_dir():
        print(f"Çalışma klasörü bulunamadı veya work/ dışında: {value}")
        return None
    return run_dir


def cmd_fetch_extract(s, args) -> int:
    """Ağsız: onay.json'daki dahil kaynakların yerel PDF/özetinden YENİ dizine sentez paketi. DB/aşama yok."""
    from .fetch_extract import ExtractError, build_package
    run_dir = _work_run_dir(s, args.run_dir)
    if run_dir is None:
        return 2
    picks = {}
    for item in args.pdf or []:
        sid, sep, pre = item.partition("=")
        if not sep or not sid.strip() or len(pre.strip()) < 8:
            print(f"Geçersiz --pdf değeri (beklenen KİMLİK=<en az 8 karakter sha önek>): {item}")
            return 2
        picks[sid.strip()] = pre.strip()
    try:
        res = build_package(run_dir, Path(args.out), s.paths.raw, picks, soru=args.soru)
    except ExtractError as exc:
        print(f"fetch-extract HATASI (paket üretilmedi): {exc}")
        return 1
    print(f"Paket üretildi: {res.out_dir}")
    for e in res.entries:
        print(f"  {e['aday_no']}: {e['durum']} · {e.get('erisim_duzeyi', 'hariç')}")
    for n in res.notes:
        print(f"  NOT: {n}")
    print(f"Ayrıntı: {res.out_dir / 'cikarim_raporu.md'} (aşama ilerletilmedi)")
    return 0


def cmd_run_pipeline(s, args) -> int:
    """Salt okunur plan: aşama çalıştırmaz, DB/dosya yazmaz, ağ/model çağrısı yapmaz."""
    from .pipeline_plan import build_plan
    if not args.plan:
        print("Bu sürümde yalnız --plan desteklenir; hiçbir aşama çalıştırılmaz.")
        return 2
    run_dir = _work_run_dir(s, args.run_dir)
    if run_dir is None:
        return 2
    paket = None
    if args.paket:
        paket = _work_run_dir(s, args.paket)
        if paket is None:
            return 2
    p = build_plan(s, run_dir, paket)
    print("\n".join(p.lines()))
    return 1 if p.engel else 0


def cmd_audit_export(s, args) -> int:
    """Ağsız: yapısal atıf kontrolü geçerse temiz bağlamlı denetçi paketi YENİ dizine. Denetim kaydı/aşama yok."""
    from .audit_export import AuditBlocked, export_audit
    packet = _work_run_dir(s, args.paket_dir)
    if packet is None:
        return 2
    try:
        ap = export_audit(packet, Path(args.sentez), Path(args.out),
                          Path(args.surec_eki) if args.surec_eki else None)
    except AuditBlocked as exc:
        print(f"Denetim paketi HAZIRLANMADI: {exc}")
        for e in exc.errors:
            print(f"  - {e}")
        return 1
    print(f"Denetim paketi: {ap.out_dir} (denetim_durumu: hazirlandi_denetlenmedi)")
    print("  denetim.istem.md, sistem.md, kullanici.md, manifest.json")
    print(f"YENİ/TEMİZ bir oturumda çalıştırıp çıktıyı {ap.task.output_path} olarak kaydedin. Aşama ilerletilmedi.")
    print(f"Paket kimliği: {ap.manifest['paket_kimligi']}")
    print("advance/publish için: rapor -> work/<koşu>/denetim.md, manifest.json -> work/<koşu>/denetim_manifest.json; "
          "rapor 'Denetlenen paket: <kimlik>' satırını içermeli ve sentez work/<koşu>/sentez.md ile aynı olmalı.")
    return 0


def cmd_synthesis_export(s, args) -> int:
    """Manuel sentez alışverişi: istemleri + manifesti YENİ bir dizine yazar. API/DB/anahtar yok."""
    from .synthesis import PacketError, export_packet
    run_dir = _work_run_dir(s, args.run_dir)
    if run_dir is None:
        return 2
    try:
        pk, man = export_packet(run_dir, Path(args.out))
    except PacketError as exc:
        print(f"Dışa aktarma hatası: {exc}")
        return 1
    out = Path(args.out).resolve()
    print(f"Dışa aktarıldı: {out}")
    print("  sentez.istem.md (sistem + veri uyarısı + görev), sistem.md, kullanici.md, manifest.json")
    kaynaklar = ", ".join("{}({})".format(x["id"], x["erisim"]) for x in man["kaynaklar"])
    print(f"  Kaynaklar: {kaynaklar}; dışlanan: {', '.join(man['dislanan']) or '-'}")
    print(f"Manuel sentezi kaydedin: {out / 'sentez.md'} (koşunun sentez.md dosyası değiştirilmez).")
    print(f"Denetim: python -m ybs_asistan synthesis-check {out / 'manifest.json'} <sentez dosyası>")
    return 0


def cmd_synthesis_check(s, args) -> int:
    """Manuel sentez dosyasının yapısal atıf kontrolü; paket değişmişse hata. Aşama ilerletmez, yayımlamaz."""
    from .synthesis import PacketChangedError, PacketError, check_citations, load_verified_packet
    try:
        pk = load_verified_packet(Path(args.manifest), allowed_root=s.paths.work)
    except PacketChangedError as exc:
        print(f"PAKET DEĞİŞMİŞ: {exc}")
        return 3
    except PacketError as exc:
        print(f"Manifest/paket hatası: {exc}")
        return 2
    try:
        text = Path(args.sentez).read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Sentez dosyası okunamadı: {exc.__class__.__name__}")
        return 2
    rep = check_citations(text, pk)
    print(f"Sonuç: {'GEÇTİ (yapısal)' if rep.ok else 'GEÇMEDİ'}")
    for e in rep.errors:
        print(f"  - {e}")
    print(f"Atıflanan: {', '.join(sorted(rep.cited)) or '-'}; atıflanmayan (künye hariç): {', '.join(sorted(rep.uncited)) or '-'}")
    print(rep.note)
    return 0 if rep.ok else 1


def cmd_synthesis_run(s, args) -> int:
    """Kontrollü sentez çalıştırma; varsayılan yalnız plan. Ayrıntı: synthesis_run.py."""
    from .synthesis_run import execute
    return execute(s, Path(args.manifest), real=args.gercek, name=args.cikti_adi)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ybs", description="YBS araştırma asistanı (Aşama 1, manuel)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor", help="ortam ve ayar kontrolü")
    sub.add_parser("init", help="klasörleri ve SQLite şemasını oluştur")
    n = sub.add_parser("new-run", help="tek konu için manuel koşu aç")
    n.add_argument("--title", help="manuel koşu başlığı (--secim verilmezse zorunlu)")
    n.add_argument("--secim", metavar="YYYY-MM-DD",
                   help="kaydedilmiş konu seçiminden aç (plans/konu_secimleri/<tarih>.json); kayıt koşuya bağlanır")
    n.add_argument("--slug")
    n.add_argument("--kw-tr", default="")
    n.add_argument("--kw-en", default="")
    n.add_argument("--date", help="YYYY-MM-DD (varsayılan: bugün, Europe/Istanbul)")
    sub.add_parser("status", help="koşuları listele")
    sub.add_parser("resume", help="yarım/kaçırılan işleri göster (çalıştırmaz)")
    a = sub.add_parser("advance", help="kanıt dosyası varsa aşamayı tamamla")
    a.add_argument("run_id", type=int)
    a.add_argument("stage", choices=[st.value for st in Stage])
    a.add_argument("--note")
    ap = sub.add_parser("approve", help="insan onayı kapısı")
    ap.add_argument("run_id", type=int)
    ap.add_argument("--note")
    pb = sub.add_parser("publish", help="denetimden geçen raporu reports/ altına yayımla")
    pb.add_argument("run_id", type=int)
    pr = sub.add_parser("publish-revision", help="tamamlanmış koşuya bağımsız denetimden 'gecti' almış yeni rapor "
                                                 "sürümü ekle (surum-N; ilk yayın ve denetim geçmişi korunur)")
    pr.add_argument("run_id", type=int)
    pr.add_argument("--taslak", required=True, help="work/<koşu>/ altındaki düzeltilmiş taslak klasörü (sentez.md)")
    pr.add_argument("--denetim", required=True, help="audit-export paketi: manifest.json + denetçinin denetim.md'si")
    ig = sub.add_parser("ingest", help="yayımlanan raporu denetim bağını doğrulayarak wiki/ dizinine bağla (ağsız)")
    ig.add_argument("run_id", type=int)
    for name, hlp in (("discover", "OpenAlex+Crossref ile aday topla (ağ erişimi)"),
                      ("enrich", "Crossref DOI, DOAJ hakem ve OA bağlantı doğrulaması (ağ erişimi)"),
                      ("render", "eleme.json ile aday listesini yeniden üret")):
        sp = sub.add_parser(name, help=hlp)
        sp.add_argument("run_id", type=int)
        if name in ("discover", "enrich"):
            sp.add_argument("--force", action="store_true", help="önbelleği yok say, tüm sorguları yeniden gönder")
        if name == "discover":
            sp.add_argument("--sorgu", metavar="SORGU_ID",
                            help="yalnız bu sorgu ağ çağrısına uygun; diğerleri yalnız önbellekten, yoksa kapsam dışı")
        if name == "enrich":
            sp.add_argument("--ids", help="yalnız bu adaylar (virgülle: A05,A11); ağ çağrısını sınırlar")
    cp = sub.add_parser("check-pages", help="makale/dergi sayfası: eşleşme, OA tam metin, hakem politikası (ağ erişimi)")
    cp.add_argument("run_id", type=int)
    cp.add_argument("--ids", required=True)
    cp.add_argument("--force", action="store_true")
    cp.add_argument("--konumlar", action="store_true", help="OpenAlex tekil kayıttan diğer yasal OA konumlarını da dene")
    asp = sub.add_parser("assess", help="ağsız: kaynak türü, hakem, erişim ve kural tabanlı karar önerisi")
    asp.add_argument("run_id", type=int)
    ro = sub.add_parser("reopen", help="onaydan ÖNCE bir koşuyu önceki aşamaya geri aç (gerekçe zorunlu)")
    ro.add_argument("run_id", type=int)
    ro.add_argument("--to", required=True, choices=["planned", "searched"])
    ro.add_argument("--reason", required=True)
    st = sub.add_parser("set-title", help="koşunun DB konu başlığını güncelle (gerekçe zorunlu; dosya değişmez; "
                                            "konu başka koşularla paylaşılıyorsa reddedilir)")
    st.add_argument("run_id", type=int)
    st.add_argument("--title", required=True)
    st.add_argument("--reason", required=True)
    ik = sub.add_parser("iceaktar-kontrol", help="salt okunur: iceaktarim/ altındaki WoS/Scopus dosyalarını denetle")
    ik.add_argument("dosya", nargs="?")
    cr = sub.add_parser("cancel-run", help="koşuyu kullanıcı kararıyla iptal et (silmez; gerekçe zorunlu)")
    cr.add_argument("run_id", type=int)
    cr.add_argument("--reason", required=True)
    sa = sub.add_parser("sync-access", help="ağsız, idempotent: kaynaklar.json erisim_duzeyi -> "
                                            "sources.synthesis_access_level (access_level değişmez)")
    sa.add_argument("run_ids", type=int, nargs="*", help="koşu numaraları (varsayılan: tümü)")
    sa.add_argument("--kuru", action="store_true", help="yalnız farkları göster; DB'ye yazma")
    sub.add_parser("verify-raw", help="raw/ dosyalarının SHA-256 bütünlüğünü denetle")
    sub.add_parser("budget", help="salt okunur model bütçesi ve çağrı defteri özeti (UTC)")
    spv = sub.add_parser("synthesis-preview", help="ağsız: sentez paketinin kaynak/erişim/karakter özeti (dosya yazmaz)")
    spv.add_argument("run_dir", help="work/ altındaki koşu klasörü (ad veya yol)")
    fx = sub.add_parser("fetch-extract", help="ağsız: onay.json + yerel PDF/özet -> YENİ dizine kaynaklar.json + metin/")
    fx.add_argument("run_dir", help="work/ altındaki koşu klasörü (ad veya yol)")
    fx.add_argument("--out", required=True, help="henüz var olmayan, koşu klasörü ve raw/ dışındaki dizin")
    fx.add_argument("--pdf", action="append", help="birden çok yerel PDF varsa seçim: KİMLİK=<sha256 önek> (tekrarlanabilir)")
    fx.add_argument("--soru", help="pakete üst düzey 'soru' alanı (tek satır, ≤500 karakter; sınırlı sentez paketi)")
    rpp = sub.add_parser("run-pipeline", help="salt okunur: doğrulanan durum, sıradaki işlem ve engel (yalnız --plan)")
    rpp.add_argument("run_dir", help="work/ altındaki koşu klasörü (ad veya yol)")
    rpp.add_argument("--plan", action="store_true", help="yalnız planla; hiçbir aşamayı çalıştırma (zorunlu)")
    rpp.add_argument("--paket", help="kaynak paketi dizini (work/ altında; kaynaklar.json + metin/). Varsayılan: koşu klasörü")
    aex = sub.add_parser("audit-export", help="ağsız: atıf kontrolü + temiz bağlamlı denetçi paketi YENİ dizine")
    aex.add_argument("paket_dir", help="work/ altındaki sentez paketi (kaynaklar.json + metin/)")
    aex.add_argument("sentez", help="denetlenecek sentez dosyası")
    aex.add_argument("--out", required=True, help="henüz var olmayan, paket dışındaki dizin")
    aex.add_argument("--surec-eki", help="isteğe bağlı süreç eki (UTF-8): denetçiye <SUREC_EKI> verisi olarak sunulur, "
                                         "SHA-256'sı paket kimliğine girer; değişirse denetim bağı bozulur")
    sex = sub.add_parser("synthesis-export", help="manuel sentez: istemler + manifest YENİ dizine (API yok)")
    sex.add_argument("run_dir", help="work/ altındaki koşu klasörü (ad veya yol)")
    sex.add_argument("--out", required=True, help="henüz var olmayan, koşu klasörü dışındaki dizin")
    sck = sub.add_parser("synthesis-check", help="manuel sentezin yapısal atıf denetimi (aşama ilerletmez)")
    sck.add_argument("manifest", help="synthesis-export ile üretilen manifest.json")
    sck.add_argument("sentez", help="denetlenecek sentez dosyası")
    srn = sub.add_parser("synthesis-run", help="kontrollü sentez: varsayılan yalnız plan; --gercek + onay ile tek çağrı")
    srn.add_argument("manifest", help="synthesis-export ile üretilen manifest.json")
    srn.add_argument("--gercek", action="store_true", help="tek gerçek sağlayıcı çağrısı (ayrıca onay ister)")
    srn.add_argument("--cikti-adi", help="work/<koşu>/sentez_calismalari/ altındaki yeni dizin adı (varsayılan: UTC zaman)")
    isc = sub.add_parser("isci", help="arka plan işçisi: --plan (salt okunur karar), --sec (konu seçimi), "
                                      "--onayla (kullanıcı onayıyla koşu aç); çıktı JSON")
    kip = isc.add_mutually_exclusive_group(required=True)
    kip.add_argument("--plan", action="store_true",
                     help="salt okunur: yarın için iş var mı? (seçim, koşu, DB içeriği, kilit veya günlük yazmaz)")
    kip.add_argument("--sec", action="store_true", help="kayıt yoksa otomatik konu seç (koşu açmaz, onay sayılmaz)")
    kip.add_argument("--calistir", action="store_true",
                     help="yetkili koşuyu aday toplamaya kadar yürüt (ağ: OpenAlex/Crossref); elemede durur")
    kip.add_argument("--onayla", action="store_true",
                     help="başlatıcıda gösterilen seçimi onayla: koşuyu aç ve işçiye eleme kapısına kadar yetki ver")
    isc.add_argument("--tarih", help="YYYY-MM-DD (varsayılan: yarın, Europe/Istanbul; --onayla için zorunlu)")
    isc.add_argument("--revizyon", type=int, help="--onayla: gösterilen seçim revizyonu")
    isc.add_argument("--sha256", help="--onayla: gösterilen seçim kaydının SHA-256 değeri")
    return p


def cmd_isci(s, args) -> int:
    from .isci import cmd_isci as _cmd
    return _cmd(s, args)


COMMANDS = {
    "doctor": cmd_doctor, "init": cmd_init, "new-run": cmd_new_run, "status": cmd_status,
    "resume": cmd_resume, "advance": cmd_advance, "approve": cmd_approve, "publish": cmd_publish, "publish-revision": cmd_publish_revision, "ingest": cmd_ingest,
    "reopen": cmd_reopen, "set-title": cmd_set_title, "cancel-run": cmd_cancel_run, "iceaktar-kontrol": cmd_iceaktar_kontrol, "assess": cmd_assess, "check-pages": cmd_check_pages, "discover": cmd_discover, "enrich": cmd_enrich, "render": cmd_render, "verify-raw": cmd_verify_raw, "sync-access": cmd_sync_access, "budget": cmd_budget,
    "fetch-extract": cmd_fetch_extract, "audit-export": cmd_audit_export, "run-pipeline": cmd_run_pipeline, "synthesis-preview": cmd_synthesis_preview, "synthesis-export": cmd_synthesis_export,
    "synthesis-check": cmd_synthesis_check, "synthesis-run": cmd_synthesis_run, "isci": cmd_isci,
}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    return COMMANDS[args.cmd](load_settings(), args)


if __name__ == "__main__":
    raise SystemExit(main())
