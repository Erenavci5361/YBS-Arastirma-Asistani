"""Salt okunur run-pipeline planlayıcısı (ilk sürüm: yalnız --plan).

Hiçbir aşamayı çalıştırmaz. Koşunun durumunu mevcut doğrulayıcılarla değerlendirir ve sıradaki işlemi /
durma nedenini bildirir. Kalıcı araştırma durumunu değiştirmez: DB oluşturulmaz/göç ettirilmez, araştırma
dosyası/kilit/rezervasyon yazılmaz, ağ veya model çağrısı yapılmaz. Sınır: WAL kipindeki DB okunurken SQLite'ın
geçici paylaşımlı bellek dosyası -shm içindeki okuma işaretleri değişebilir. Kaynak/sentez tam metni yazdırılmaz.

Kaynak paketi: varsayılan koşu klasörü (kaynaklar.json + metin/); --paket <dizin> verilirse YALNIZ o dizinden
okunur. onay.json, sentez.md ve denetim dosyaları her zaman koşu klasöründedir; denetim manifestinin paket
klasörü seçilen paketle aynı olmalıdır (başka pakete ait karar geçmez).

SQLite okuma (yan etkisiz VE tutarlı; kanıtlanamazsa "DB güvenle okunamadı"):
- -wal ve -shm birlikte varsa (açık bağlantı/WAL verisi olabilir): `mode=ro`. Kilitli tek okuma işlemi WAL'daki
  commit edilmiş veriyi görür; yeni dosya oluşturmaz, DB/WAL'ı değiştirmez. Yalnız geçici paylaşımlı bellek
  dizini -shm içindeki okuma işaretleri güncellenebilir (kalıcı durum değildir).
- Hiç yan dosya yoksa: `immutable=1` (dosya yaratmaz). immutable WAL'ı ve eşzamanlı yazıcıyı GÖRMEZ; bu yüzden
  okuma öncesi ve sonrası yan dosya olmadığı ve DB baytlarının (SHA-256) değişmediği doğrulanır. Aksi hâlde
  sonuç reddedilir.
- Kısmi yan dosya (yalnız -wal / yalnız -shm) veya -journal varsa: okunmaz (ro yeni dosya yaratır, immutable
  eski/tutarsız okur).
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path

from .stages import ORDER, Stage

MAX_ERR = 3
ERR_LEN = 140


@dataclass
class Plan:
    run_dir: Path
    paket: Path | None = None
    paket_secili: bool = False
    stage: Stage | None = None
    dogrulanan: list[str] = field(default_factory=list)
    sonraki: str = ""
    engel: str | None = None
    notlar: list[str] = field(default_factory=list)
    onay_ok: bool = False            # DB insan onayı + geçerli onay.json
    paket_dogrulandi: bool = False   # seçilen paket sözleşme + onay uyumu + ham hash (aşama kaydından bağımsız)
    paket_ok: bool = False           # onay + kaynak paketi + ham dosya + fetched/extracted doğrulandı
    run_id: int | None = None

    def lines(self) -> list[str]:
        out = [f"Koşu: {self.run_dir.name} · DB aşaması: {self.stage or 'bilinmiyor'}",
               f"Kaynak paketi: {self.paket} ({'--paket ile seçildi' if self.paket_secili else 'varsayılan: koşu klasörü'})"]
        out += [f"  ✓ {d}" for d in self.dogrulanan]
        out += [f"  not: {n}" for n in self.notlar]
        out.append(f"Sıradaki işlem: {self.sonraki}")
        if self.engel:
            out.append(f"Engel: {self.engel}")
        out.append("(Plan modu: hiçbir aşama çalıştırılmadı; kalıcı araştırma durumu değiştirilmedi. "
                   "WAL okuması -shm okuma işaretlerini etkileyebilir.)")
        return out


def _short(errs) -> str:
    errs = [str(e).replace("\n", " ") for e in errs]
    head = "; ".join(e[:ERR_LEN] for e in errs[:MAX_ERR])
    return head + (f" (+{len(errs) - MAX_ERR} hata)" if len(errs) > MAX_ERR else "")


@dataclass
class DbRead:
    durum: str                       # "ok" | "yok" | "guvensiz"
    neden: str = ""
    runs: list[tuple] = field(default_factory=list)          # (id, stage, work_dir)
    motor_runs: frozenset = frozenset()                       # tamamlanmış sentez çağrısı olan run_id'ler


def _side(db_path: Path) -> dict[str, bool]:
    return {s: Path(f"{db_path}{s}").exists() for s in ("-wal", "-shm", "-journal")}


def _sha_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _query(conn: sqlite3.Connection) -> tuple[list[tuple], frozenset]:
    conn.execute("BEGIN")                     # tüm sorgular tek okuma işleminde (tutarlı anlık görüntü)
    try:
        runs = [tuple(r) for r in conn.execute("SELECT id, stage, work_dir FROM runs").fetchall()]
        motor = frozenset()
        if conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='llm_calls'").fetchone():
            motor = frozenset(r[0] for r in conn.execute(
                "SELECT DISTINCT run_id FROM llm_calls WHERE status='tamamlandi' AND role='synthesizer'"))
        return runs, motor
    finally:
        conn.execute("COMMIT")


def read_db_state(db_path: Path) -> DbRead:
    """Yan etkisiz ve tutarlı okuma; kanıtlanamazsa durum='guvensiz'. Hiçbir koşulda DB oluşturmaz."""
    db_path = Path(db_path)
    if not db_path.is_file():
        return DbRead("yok", "DB dosyası yok")
    side = _side(db_path)
    if side["-journal"]:
        return DbRead("guvensiz", "-journal (yarım işlem günlüğü) var")
    try:
        if side["-wal"] and side["-shm"]:
            conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, isolation_level=None)
            try:
                runs, motor = _query(conn)
            finally:
                conn.close()
            return DbRead("ok", "mode=ro (WAL)", runs, motor)
        if side["-wal"] or side["-shm"]:
            return DbRead("guvensiz", "kısmi WAL yan dosyası (yalnız " + ("-wal" if side["-wal"] else "-shm") + ")")
        before = _sha_file(db_path)
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?immutable=1", uri=True, isolation_level=None)
        try:
            runs, motor = _query(conn)
        finally:
            conn.close()
        if any(_side(db_path).values()) or _sha_file(db_path) != before:
            return DbRead("guvensiz", "okuma sırasında eşzamanlı yazıcı/değişiklik algılandı")
        return DbRead("ok", "immutable (WAL yok, öncesi/sonrası doğrulandı)", runs, motor)
    except (sqlite3.Error, OSError) as exc:
        return DbRead("guvensiz", f"okuma hatası: {exc.__class__.__name__}")


def _db_info(db_path: Path, run_dir: Path, plan: Plan) -> tuple[int | None, bool, str | None]:
    """(run_id, motor sentez çağrısı var mı, güvensizlik nedeni). Güvensiz okuma ONAY YOK sayılmaz."""
    res = read_db_state(db_path)
    if res.durum == "guvensiz":
        return None, False, res.neden
    if res.durum == "yok":
        plan.notlar.append("DB yok; plan DB oluşturmaz.")
        return None, False, None
    row = next((r for r in res.runs if Path(r[2]).resolve() == run_dir.resolve()), None)
    if row is None:
        plan.notlar.append("Bu klasör için DB koşu kaydı yok.")
        return None, False, None
    plan.stage = Stage(row[1]) if row[1] else None
    return row[0], row[0] in res.motor_runs, None


def _reached(plan: Plan, stage: Stage) -> bool:
    return plan.stage is not None and ORDER.index(plan.stage) >= ORDER.index(stage)


def _manifest_pkg(manifest: Path) -> Path | None:
    try:
        return Path(json.loads(manifest.read_bytes().decode("utf-8"))["paket_klasoru"]).resolve()
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError):
        return None


def _pkg_ref(pkg: Path, work: Path) -> str:
    try:
        return pkg.relative_to(work.resolve()).as_posix()
    except ValueError:
        return str(pkg)


def build_plan(settings, run_dir: Path, paket: Path | None = None) -> Plan:
    from .approval import load_approval
    from .audit_export import BOUND_MANIFEST, check_audit_binding, check_audit_report
    from .synthesis import PacketError, build_synthesis_task, check_citations

    run = Path(run_dir).resolve()
    pkg = Path(paket).resolve() if paket is not None else run
    plan = Plan(run, pkg, paket is not None)
    pref = _pkg_ref(pkg, settings.paths.work)
    rid, motor, unsafe = _db_info(settings.paths.state_db, run, plan)
    ref = str(rid) if rid is not None else "<id>"
    if unsafe:
        plan.sonraki = "DB'ye açık yazıcı/WAL durumu çözülünce planı yeniden çalıştır; plan durumu tahmin etmez."
        plan.engel = f"DB güvenle okunamadı ({unsafe}); onay ve aşama durumu BİLİNMİYOR (onay yok sayılmadı)."
        return plan

    # 1) İnsan onayı kapısı (DB) + yapılandırılmış onay kaydı
    if rid is None:
        plan.sonraki = "Koşunun DB kaydını kontrol et ('status'); plan DB oluşturmaz."
        plan.engel = "DB'de bu koşunun kaydı bulunamadı (DB yok veya kayıt yok); insan onayı doğrulanamadı."
        return plan
    if not _reached(plan, Stage.APPROVED):
        plan.sonraki = f"İnsan onayı bekleniyor: onay.md yazıp 'approve {ref}' (insan)."
        plan.engel = "İnsan onayı yok; motor bu kapıyı kendiliğinden geçmez."
        return plan
    plan.dogrulanan.append("İnsan onayı kapısı geçilmiş (DB).")
    try:
        ap = load_approval(run)
    except ValueError as exc:
        plan.sonraki = "Yapılandırılmış onay kaydı onay.json yazılmalı/düzeltilmeli (insan; onay.md'den türetilmez)."
        plan.engel = f"onay.json: {_short([exc])}"
        return plan
    plan.onay_ok = True
    plan.dogrulanan.append(f"onay.json geçerli: dahil {', '.join(ap.approved)}; hariç {', '.join(ap.excluded) or '-'}.")

    # 2) Kaynak paketi (seçilen dizin veya koşu klasörü: kaynaklar.json + metin/)
    if not pkg.is_dir():
        plan.sonraki = "Geçerli bir kaynak paketi dizini ver (--paket) veya fetch-extract ile üret."
        plan.engel = f"Seçilen kaynak paketi dizini yok: {pkg}"
        return plan
    try:
        pk = build_synthesis_task(pkg)
    except PacketError as exc:
        plan.sonraki = (f"Kaynak paketi üret: 'fetch-extract {run.name} --out <yeni dizin>'; insan incelemesinden "
                        "sonra koşunun kaynak paketi olarak yerleştir.")
        plan.engel = f"Kaynak paketi geçersiz/eksik ({pkg}): {_short([exc])}"
        return plan
    try:
        owner = json.loads((pkg / "kaynaklar.json").read_text(encoding="utf-8")).get("kosu_klasoru")
    except (OSError, ValueError, AttributeError):
        owner = None
    if owner and Path(owner).resolve() != run:
        plan.sonraki = "Bu koşu için üretilmiş paketi seç."
        plan.engel = f"Seçilen paket başka bir koşu için üretilmiş: {Path(owner).name}"
        return plan
    got = {k: v.durum for k, v in pk.sources.items()}
    if got != ap.approved or set(pk.excluded) - set(ap.excluded):
        plan.sonraki = "Kaynak paketini onay.json kararlarıyla yeniden üret (fetch-extract)."
        fark = sorted(set(got) ^ set(ap.approved) | {k for k in got if k in ap.approved and got[k] != ap.approved[k]})
        plan.engel = (f"Kaynak paketi onay.json ile uyuşmuyor (kimlik/kullanım durumu farkı: {', '.join(fark) or '-'}; "
                      f"hariç farkı: {', '.join(sorted(set(pk.excluded) - set(ap.excluded))) or '-'}).")
        return plan
    raw_bad = _raw_mismatches(pkg, settings.paths.raw)
    if raw_bad:
        plan.sonraki = "Ham dosya bütünlüğünü incele ('verify-raw'); paket yeniden üretilmeden ilerleme."
        plan.engel = f"Ham dosya SHA-256 uyuşmazlığı/eksik: {', '.join(raw_bad)}"
        return plan
    plan.dogrulanan.append(f"Okunan kaynak paketi: {pkg} (kaynaklar.json sha256 "
                           f"{_sha_file(pkg / 'kaynaklar.json')[:12]}).")
    plan.dogrulanan.append("Kaynak paketi sentez sözleşmesini geçti ve onay.json ile uyumlu: "
                           + ", ".join(f"{k}({v.access})" for k, v in pk.sources.items()) + ".")
    plan.paket_dogrulandi, plan.run_id = True, rid
    for st in (Stage.FETCHED, Stage.EXTRACTED):
        if not _reached(plan, st):
            plan.sonraki = f"'advance {ref} {st}' (paket doğrulandı; aşama kaydı eksik)."
            return plan
    plan.paket_ok, plan.run_id = True, rid

    # 3) Sentez
    sentez = run / "sentez.md"
    if not sentez.is_file():
        if any(run.glob("pilot_sentez_taslagi*.md")):
            plan.notlar.append("Yalnız manuel pilot sentez taslağı var; resmî sentez.md değildir ve motor başarısı sayılmaz.")
        plan.sonraki, plan.engel = _synthesis_next(settings, pk, pref)
        return plan
    try:
        text = sentez.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        plan.sonraki, plan.engel = "sentez.md'yi UTF-8 olarak yeniden kaydet.", "sentez.md okunamadı."
        return plan
    rep = check_citations(text, pk)
    if not rep.ok:
        plan.sonraki = "Sentezi yapısal atıf hatalarına göre düzelt ('synthesis-check')."
        plan.engel = f"Yapısal atıf kontrolü geçmedi: {_short(rep.errors)}"
        return plan
    kaynak = "motor (kayıtlı tamamlanmış sentez çağrısı var)" if motor else "manuel (motor çağrısı kaydı yok)"
    plan.dogrulanan.append(f"sentez.md yapısal atıf kontrolünü geçti; köken: {kaynak}. Anlamsal doğruluk denetimde.")
    if not _reached(plan, Stage.SYNTHESIZED):
        plan.sonraki = f"'advance {ref} synthesized' (sentez kaydı eksik)."
        return plan

    # 4) Denetim
    denetim = run / "denetim.md"
    manifest = run / BOUND_MANIFEST
    if manifest.is_file():
        mpkg = _manifest_pkg(manifest)
        if mpkg != pkg:
            plan.sonraki = (f"Seçilen paket için 'audit-export {pref} work/{run.name}/sentez.md --out <yeni dizin>' ile yeni "
                            "denetim paketi hazırla ve temiz oturumda denetle.")
            plan.engel = (f"Denetim bağlantısı başka bir kaynak paketine ait ({mpkg or 'okunamadı'}); seçilen paket "
                          "için eski denetim/karar kullanılamaz.")
            return plan
    if not denetim.is_file():
        if not manifest.is_file():
            plan.sonraki = (f"'audit-export {pref} work/{run.name}/sentez.md --out <yeni dizin>' çalıştır; ardından manifest.json "
                            f"dosyasını {BOUND_MANIFEST} olarak koşuya kopyala (bu komut kopyalamaz).")
            plan.engel = f"{BOUND_MANIFEST} yok; denetim bağlantısı kurulmamış."
        else:
            bind = check_audit_binding(run, "")
            stale = [e for e in bind if "Denetlenen paket" not in e]
            if stale:
                plan.sonraki = "Girdiler değişmiş: audit-export'u yeniden çalıştırıp yeni manifesti bağla."
                plan.engel = f"Denetim paketi güncel değil: {_short(stale)}"
            else:
                plan.sonraki = ("Hazırlanmış denetim paketi YENİ/TEMİZ bir oturumda denetlenmeli; rapor denetim.md "
                                "olarak kaydedilmeli.")
                plan.engel = "Denetim paketi hazırlandı ama denetlenmedi (hazirlandi_denetlenmedi); denetim sayılmaz."
        return plan
    try:
        dtext = denetim.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        plan.sonraki, plan.engel = "denetim.md'yi düzelt.", "denetim.md okunamadı."
        return plan
    chk = check_audit_report(dtext)
    errs = list(chk.errors) + check_audit_binding(run, dtext)
    if errs:
        plan.sonraki = "Denetimi güncel girdilerle yeniden yap (audit-export + temiz oturum); eski karar kullanılamaz."
        plan.engel = f"Denetim raporu geçersiz veya girdilere bağlı değil: {_short(errs)}"
        return plan
    if chk.verdict != "gecti":
        plan.dogrulanan.append(f"Denetim raporu geçerli ve girdilere bağlı; karar: {chk.verdict}.")
        plan.sonraki = (f"'advance {ref} audited' ile kararı kaydet; sentezi yalnız işaretli maddelerde düzelt."
                        if not _reached(plan, Stage.AUDITED) else "Sentezi düzeltip yeniden denet.")
        plan.engel = f"Denetim kararı '{chk.verdict}'; yayın izni yok."
        return plan
    plan.dogrulanan.append("Denetim raporu geçerli, girdilere hash ile bağlı; karar: gecti.")

    # 5) Kayıt ve yayın
    if not _reached(plan, Stage.AUDITED):
        plan.sonraki = f"'advance {ref} audited' (denetim kararını kaydet)."
        return plan
    if not _reached(plan, Stage.PUBLISHED):
        plan.sonraki = f"'publish {ref}' (yayın kapısı raporu ve bağlantıyı yeniden doğrular)."
        return plan
    plan.dogrulanan.append("Yayın aşaması DB'de tamamlanmış.")
    if not _reached(plan, Stage.WIKI_INGESTED):
        plan.sonraki = f"'ingest {ref}' (yayımlanan raporu denetim bağını doğrulayarak wiki/ dizinine bağlar)."
        return plan
    plan.dogrulanan.append("Wiki aşaması DB'de tamamlanmış.")
    plan.sonraki = "Tamamlandı."
    return plan


def _raw_mismatches(run: Path, raw_root: Path) -> list[str]:
    from .rawstore import verify
    bad = []
    try:
        entries = json.loads((run / "kaynaklar.json").read_text(encoding="utf-8"))["kaynaklar"]
    except (OSError, ValueError, KeyError, TypeError):
        return bad
    for e in entries:
        rel, h = e.get("yerel_dosya"), e.get("yerel_sha256")
        if e.get("durum") in ("cikarildi", "haric") or not rel or not h:
            continue
        if not verify(raw_root.parent / rel, h):
            bad.append(e.get("aday_no", "?"))
    return bad


def _synthesis_next(settings, pk, pref: str) -> tuple[str, str | None]:
    from . import tokencheck
    from .providers.base import Role
    from .providers.openrouter import chat_messages
    llm = settings.llm
    manual = f"'synthesis-export {pref} --out <yeni dizin>' ile manuel sentez paketi hazırla."
    if llm.get("provider", "manual") == "manual":
        return manual, None
    model = llm.get("roles", {}).get(str(Role.SYNTHESIZER), {}).get("model", "")
    ctx = ((llm.get("pricing") or {}).get(model) or {}).get("context_window_tokens")
    chk = tokencheck.gate(llm, model, chat_messages(pk.task), max_tokens=llm.get("max_tokens"), context=ctx)
    if not chk.ok:
        return (manual + " Gerçek model adımı kapalı kalır.",
                f"Token/bağlam ön kontrolü doğrulanamadı: {chk.gerekce[:ERR_LEN]}")
    if not llm.get("allow_paid_calls"):
        return manual, "Ücretli çağrı ayarda kapalı (allow_paid_calls=false)."
    return ("Gerçek sentez yalnız 'synthesis-export' + 'synthesis-run <manifest> --gercek' ve açık insan onayıyla.",
            None)
