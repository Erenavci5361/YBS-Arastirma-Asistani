"""Arka plan işçisi (`python -m ybs_asistan isci ...`).

  isci --plan [--tarih T]                           Faz 1: salt okunur iş kararı (JSON)
  isci --sec [--tarih T]                            Faz 2: kayıt yoksa otomatik konu seçimi (onay yerine GEÇMEZ)
  isci --onayla --tarih T --revizyon R --sha256 H   Faz 2: kullanıcının gördüğü seçimden koşu aç + işçi yetkisi
  isci --calistir [--tarih T]                       Faz 3: yetkili koşuyu aday toplamaya kadar yürüt (ağ)

Faz 3 sınırı (model yok): sorgular.toml yoksa kosu.toml anahtar sözcüklerinden KURAL TABANLI üretilir,
discover + enrich çalışır, `advance searched` ile aşama kapanır. Kaynak eleme (uygunluk.json / eleme.json) ilgililik
yargısı gerektirir; ücretli API kullanılmadığından işçi burada durur (`eleme_bekliyor`) ve eleme kullanıcının
Claude Code oturumunda screen-papers skill'iyle yapılır. check-pages/assess de eleme adımının parçasıdır.

Yetki: `--onayla`, seçim kaydının koşu bağına `isci_onayi` yazar (aynı atomik yazım, tarih kilidi altında) ve
stage_log'a `worker_authorized` olayı ekler. İşçi yalnız bu yetkisi olan koşuyu, yalnız kaynak eleme kapısına
kadar sürdürebilir; elle (`new-run --title` veya `new-run --secim`) açılmış koşudan yetki türetilmez.

Masaüstü başlatıcı açılışta bu komutu çağırır ve JSON sonucuna göre davranır. Bu fazda:
- Seçim kaydı, koşu, DB içeriği, kilit veya günlük oluşturulmaz/değiştirilmez; ağ ve model çağrısı yoktur.
  (SQLite, WAL kipindeki DB'yi `mode=ro` açarken kendi -shm/-wal yan dosyalarını oluşturabilir; bunlar veri değildir.)
- Seçim kaydı doğrudan okunur (tarih kilidi ALINMAZ: kilit dosyası yazmak salt okunurluğu bozar). Yazıcı tamamlanmış
  geçici dosyayı atomik olarak yayımladığı için yarım JSON okunmaz; açılış yarıda kalmışsa `acilis_yarim_kaldi` döner.
- Mevcut bir koşunun varlığından işçi yetkisi türetilmez: devam yetkisi Faz 2'deki açık onay kaydına bağlıdır.
- Bozuk/erişilemeyen/tutarsız kayıt "iş yok" sayılmaz; `okuma_hatasi` veya `cakisma` olarak insana bildirilir.

Kararlar (`karar`):
  uygun_konu_yok        seçim yok, koşu yok, plan havuzunda uygun aday yok                 (iş yok)
  secim_iptal           seçim kaydı kullanıcı tarafından iptal edildi (konu_secimi iptal)       (iş yok)
  kosu_iptal            seçime bağlı koşu kullanıcı tarafından iptal edildi (cancel-run)       (iş yok)
  uretim_baslamadi      seçim yok, koşu yok; profildeki uretim_baslangic_gunu henüz gelmedi     (iş yok)
  ara_gun               seçim yok, koşu yok; profildeki koşu aralığı (kosu_araligi_gun) dolmadı  (iş yok)
  secim_gerekli         seçim yok, koşu yok, en az bir uygun aday var                       (iş var)
  acilis_onayi_bekliyor seçim var, koşuya bağlı değil, aynı tarihte koşu yok                (iş var: onay iste)
  acilis_yarim_kaldi    seçimden açılış başlamış (kosu.toml/DB) ama seçim bağı yazılmamış   (insan; yeniden denenebilir)
  kosu_suruyor          tek, seçime bağlı koşu eleme öncesinde ve pending/running           (iş var: Faz 2 yetkisi gerekir)
  eleme_bekliyor        adaylar toplandı (searched); eleme Claude Code oturumunda yapılır   (insan bekleniyor)
  insan_incelemesinde   seçime bağlı koşu eleme kapısında veya ilerisinde                  (insan bekleniyor)
  tamamlandi            seçime bağlı koşu wiki aktarımıyla bitti                            (iş yok)
  kosu_hatali           seçime bağlı koşu `failed`                                          (insan gerekli)
  elle_acilmis_kosu     tarihte seçime bağlı olmayan koşu var; işçi devralmaz              (iş yok)
  cakisma               seçim ile koşular uyuşmuyor (farklı konu, ikinci koşu, kayıp koşu)  (insan gerekli)
  okuma_hatasi          seçim kaydı, plan veya DB okunamadı ya da durumu tutarsız           (insan gerekli)
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import tomllib
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from . import db
from . import konu_secimi as ks
from .stages import ORDER, RunStatus, Stage

SONUC_SURUMU = 1
_IS_VAR = {"secim_gerekli", "acilis_onayi_bekliyor", "kosu_suruyor"}
_INSAN = {"acilis_onayi_bekliyor", "acilis_yarim_kaldi", "eleme_bekliyor", "insan_incelemesinde", "kosu_hatali", "cakisma",
          "okuma_hatasi"}
_ELEME = ORDER.index(Stage.SCREENED)


class _Okunamadi(Exception):
    pass


def _kosular(s, tarih: str) -> list[dict]:
    """O tarihteki koşular (salt okunur). DB yoksa boş liste; DB oluşturulmaz."""
    yol = s.paths.state_db
    if not yol.exists():
        return []
    try:
        # as_uri() '#', '?', '%' gibi karakterleri kodlar; aksi halde mode=ro URI parçasına kayıp yazılabilir DB açılır.
        c = sqlite3.connect(f"{yol.resolve().as_uri()}?mode=ro", uri=True)
        try:
            # LEFT JOIN: konu satırı eksik koşu da görünür kalsın (başlığı boş -> seçimle çakışır).
            rows = c.execute("SELECT r.id, r.status, r.stage, r.work_dir, t.title, t.slug, r.error FROM runs r "
                             "LEFT JOIN topics t ON t.id=r.topic_id WHERE r.run_date=? ORDER BY r.id",
                             (tarih,)).fetchall()
        finally:
            c.close()
    except sqlite3.Error as exc:
        raise _Okunamadi(f"Veritabanı okunamadı ({type(exc).__name__}: {exc}).") from exc
    return [{"run_id": i, "status": st, "stage": sg, "work_dir": wd, "baslik": b or "", "slug": sl, "error": er}
            for i, st, sg, wd, b, sl, er in rows]


def _kayit(s, tarih: str) -> tuple[dict | None, str | None]:
    p = ks.kayit_yolu(s, tarih)
    try:
        ham = p.read_bytes()
    except FileNotFoundError:
        return None, None
    except OSError as exc:
        raise _Okunamadi(f"{p.name} okunamadı ({type(exc).__name__}).") from exc
    try:
        kayit = json.loads(ham.decode("utf-8"))
        secim = kayit["secim"]
        if not isinstance(kayit, dict) or not isinstance(secim, dict) or not isinstance(secim["baslik"], str):
            raise TypeError
        if not secim["baslik"].strip():
            raise ValueError("boş başlık")
        if not isinstance(secim.get("arastirma_sorusu") or "", str):
            raise TypeError
        bag = kayit.get("kosu")
        if bag is not None and not (isinstance(bag, dict) and type(bag.get("run_id")) is int
                                    and isinstance(bag.get("work_dir"), str)):
            raise TypeError
    except (ValueError, KeyError, TypeError) as exc:      # ValueError: Unicode/JSON hataları + boş başlık
        raise _Okunamadi(f"{p.name} bozuk veya beklenmeyen yapıda; elle incelenmeli ({type(exc).__name__}).") from exc
    if kayit.get("tarih") != tarih:
        raise _Okunamadi(f"{p.name} içindeki tarih ({kayit.get('tarih')!r}) dosya adıyla uyuşmuyor.")
    return kayit, hashlib.sha256(ham).hexdigest()


def _ayni_yol(a: Path, b: Path) -> bool:
    try:
        return a.resolve() == b.resolve()
    except OSError:
        return False


def _secim_bagi(s, kosu: dict, tarih: str, sha: str) -> str:
    """Bağsız koşunun kosu.toml'u bu tarihin seçim kaydıyla ilişkisi:
    'ayni' (aynı kayıt ve aynı SHA-256: yarım açılış, yeniden deneme tamamlar) · 'farkli' (aynı kayıt, başka
    revizyon: new-run --secim reddeder) · 'yok' (seçime bağlı değil) · 'okunamadi'."""
    p = Path(kosu["work_dir"]) / "kosu.toml"
    if not p.exists():
        return "yok"
    try:
        with p.open("rb") as fh:
            t = tomllib.load(fh)
    except (OSError, ValueError):            # ValueError: TOMLDecodeError ve UnicodeDecodeError
        return "okunamadi"
    if t.get("secim_kaydi") != f"plans/konu_secimleri/{tarih}.json":
        return "yok"
    return "ayni" if t.get("secim_sha256") == sha else "farkli"


def _gecerli_onay(s, bag: dict, kosu: dict) -> bool:
    """İşçi yetkisi: bağdaki isci_onayi tam ve açılış kimliğiyle tutarlı olmalı, kosu.toml açılışı işçiye ait."""
    o = bag.get("isci_onayi")
    if not (isinstance(o, dict) and o.get("kaynak") == "baslatici" and o.get("kapsam") == ONAY_KAPSAMI
            and o.get("secim_sha256") == bag.get("kayit_sha256")
            and type(o.get("secim_revizyon")) is int and o.get("secim_revizyon") == bag.get("kayit_revizyon")):
        return False
    try:
        with (Path(kosu["work_dir"]) / "kosu.toml").open("rb") as fh:
            t = tomllib.load(fh)
    except (OSError, ValueError):
        return False
    return t.get("acilis") == "isci_onayi" and t.get("secim_sha256") == bag.get("kayit_sha256")


def _durum_karari(kosu: dict) -> tuple[str, str]:
    """Tanınan (status, stage) çiftlerinden karar; diğer her şey tutarsız veri sayılır."""
    rid, st, sg = kosu["run_id"], kosu["status"], kosu["stage"]
    try:
        idx = -1 if sg is None else ORDER.index(Stage(sg))
    except ValueError:
        return "okuma_hatasi", f"Koşu #{rid} tanınmayan aşama değeri taşıyor ({sg!r}); elle incelenmeli."
    if st == RunStatus.FAILED and db.is_cancelled(kosu.get("error")):
        return "kosu_iptal", f"Koşu #{rid} kullanıcı kararıyla iptal edildi."
    if st == RunStatus.FAILED:
        return "kosu_hatali", f"Koşu #{rid} hata durumunda; elle incelenmeli."
    # Motorun ürettiği çiftler: (None, pending) yeni koşu; (planned|searched, running) complete_stage/reopen.
    if sg == Stage.SEARCHED and st == RunStatus.RUNNING:
        return "eleme_bekliyor", (f"Koşu #{rid} adayları toplandı; kaynak eleme (screen-papers) Claude Code "
                                  "oturumunda yapılmalı.")
    if (idx == -1 and st == RunStatus.PENDING) or (0 <= idx < _ELEME and st == RunStatus.RUNNING):
        return "kosu_suruyor", (f"Koşu #{rid} kaynak elemesinden önce ('{sg or 'başlamadı'}'); "
                                "işçinin sürdürmesi Faz 2 onay kaydına bağlı.")
    if sg == ORDER[-1] and st == RunStatus.DONE:
        return "tamamlandi", f"Koşu #{rid} tamamlandı."
    if _ELEME <= idx < len(ORDER) - 1 and st in (RunStatus.WAITING_HUMAN, RunStatus.RUNNING):
        return "insan_incelemesinde", f"Koşu #{rid} '{sg}' aşamasında; sıradaki adım insanda."
    return "okuma_hatasi", f"Koşu #{rid} tutarsız durumda (status={st!r}, stage={sg!r}); elle incelenmeli."


def planla(s, tarih: str | None = None, simdi: datetime | None = None) -> dict:
    """Salt okunur iş kararı. Seçim/koşu/DB içeriği değişmez."""
    tarih = tarih or ks.hedef_tarih(s.timezone, simdi)
    sonuc: dict = {"surum": SONUC_SURUMU, "hedef_tarih": tarih, "saat_dilimi": s.timezone,
                   "karar": None, "is_var": False, "insan_gerekli": False, "gerekce": "",
                   "secim": None, "kosu": None, "diger_kosular": [], "isci_yetkisi": False}

    def bitir(karar: str, gerekce: str) -> dict:
        sonuc.update(karar=karar, gerekce=gerekce, is_var=karar in _IS_VAR, insan_gerekli=karar in _INSAN)
        return sonuc

    try:
        ks.kayit_yolu(s, tarih)                     # tarih doğrulaması
    except ks.SecimHatasi as exc:
        return bitir("okuma_hatasi", str(exc))
    try:
        kayit, sha = _kayit(s, tarih)
        kosular = _kosular(s, tarih)
    except _Okunamadi as exc:
        return bitir("okuma_hatasi", str(exc))

    if kayit is None:
        if kosular:
            sonuc["diger_kosular"] = kosular
            return bitir("elle_acilmis_kosu", f"{tarih} için seçim kaydı yok, ancak koşu açılmış "
                         f"({', '.join('#%s' % k['run_id'] for k in kosular)}); işçi bu koşuyu devralmaz.")
        bekle = ks.uretim_bekleme_nedeni(s, tarih)
        if bekle:
            return bitir("uretim_baslamadi", bekle)
        try:
            neden = ks.ara_gun_nedeni(s, tarih)
        except (ks.SecimHatasi, sqlite3.Error, OSError) as exc:
            return bitir("okuma_hatasi", f"Koşu aralığı denetlenemedi ({type(exc).__name__}: {exc}).")
        if neden:
            return bitir("ara_gun", neden)
        try:
            b = ks.baglam_kur(s, tarih)
            uygun = [d for d in ks.degerlendir(b) if not d["tekrar"]]
        except (AttributeError, TypeError, ValueError, KeyError) as exc:
            return bitir("okuma_hatasi", f"Plan kaynakları beklenmeyen yapıda ({type(exc).__name__}); elle incelenmeli.")
        # Plan veya DB dosyası VAR ama okunamıyorsa (bozuk JSON, izin) seçim güvenilmez: "iş yok" denmez.
        # Yalnız "bulunamadı" (henüz oluşturulmamış) durumu normaldir.
        bozuk = [e for e in b.erisilemeyen if e["ad"].startswith(("plan dönemi", "konu planı", "iş durumu"))
                 and "bulunamadı" not in e["neden"]]
        if bozuk:
            return bitir("okuma_hatasi", "Plan/durum kaynakları okunamadı: "
                         + "; ".join(f"{e['ad']} ({e['neden']})" for e in bozuk))
        if not uygun:
            return bitir("uygun_konu_yok", "Bekleyen plan konusu yok ya da hepsi önceki konuların tekrarı.")
        en_iyi = ks.en_iyi_aday(s, uygun)["konu"]
        sonuc["aday_sayisi"] = len(uygun)
        sonuc["onerilen_konu"] = {"konu_id": en_iyi.get("id"), "baslik": en_iyi.get("baslik", "")}
        return bitir("secim_gerekli", f"{tarih} için seçim kaydı yok; {len(uygun)} uygun plan konusu var.")

    sec, bag = kayit["secim"], kayit.get("kosu")
    sonuc["secim"] = {"kaynak": sec.get("kaynak"), "baslik": sec["baslik"],
                      "arastirma_sorusu": sec.get("arastirma_sorusu") or None,
                      "revizyon": kayit.get("revizyon", 1), "sha256": sha,
                      "kullanici_kilidi": bool(kayit.get("kullanici_kilidi")),
                      "bagli_kosu": bag["run_id"] if bag else None}

    if kayit.get("iptal") and not bag:
        sonuc["diger_kosular"] = kosular
        return bitir("secim_iptal", f"{tarih} seçimi kullanıcı tarafından iptal edildi "
                     f"({kayit['iptal'].get('gerekce', 'gerekçe yok')}); bu tarihte koşu açılmaz.")

    if not bag:
        sonuc["diger_kosular"] = kosular
        baglar = [_secim_bagi(s, k, tarih, sha) for k in kosular]
        if baglar == ["ayni"]:
            return bitir("acilis_yarim_kaldi", "Seçimden koşu açılışı başlamış ama seçim bağı yazılmamış; "
                         "aynı açılış yeniden denenince kaldığı yerden tamamlanır.")
        if any(x != "yok" for x in baglar):
            return bitir("cakisma", "Bu tarihte seçim kaydıyla ilişkili ama tutarsız koşu var (başka revizyon, "
                         "okunamayan kosu.toml veya birden fazla koşu); elle incelenmeli.")
        if any(k["baslik"].strip().casefold() != sec["baslik"].strip().casefold() for k in kosular):
            return bitir("cakisma", f"Seçim '{sec['baslik']}', ancak aynı tarihte farklı konulu koşu "
                         "açık; hangisinin geçerli olduğuna kullanıcı karar vermeli.")
        if kosular:
            return bitir("cakisma", "Seçimle aynı başlıklı koşu elle açılmış, ancak seçim kaydına bağlı değil; "
                         "işçi devralmaz, elle incelenmeli.")
        if not (sec.get("arastirma_sorusu") or "").strip():
            return bitir("okuma_hatasi", "Seçim kaydında araştırma sorusu yok (belirtilmemiş); koşu açılamaz.")
        return bitir("acilis_onayi_bekliyor", f"{tarih} seçimi hazır; koşu açılışı için kullanıcı onayı gerekli.")

    kosu = next((k for k in kosular if k["run_id"] == bag["run_id"]), None)
    sonuc["diger_kosular"] = [k for k in kosular if k is not kosu]
    if kosu is None:
        return bitir("cakisma", f"Seçim kaydı koşu #{bag['run_id']}'e bağlı, ancak bu koşu veritabanında bu "
                     "tarihte yok.")
    sonuc["kosu"] = kosu
    # Kimlik: run_id + çalışma klasörü (başlık değil: meşru 'set-title' düzeltmesi sahte çakışma üretmesin).
    if not _ayni_yol(Path(kosu["work_dir"]), s.root / bag["work_dir"]):
        return bitir("cakisma", f"Koşu #{kosu['run_id']} klasörü seçim bağındaki klasörle uyuşmuyor.")
    if sonuc["diger_kosular"]:
        return bitir("cakisma", "Aynı tarihte seçime bağlı koşunun yanında başka koşu da açık ("
                     + ", ".join("#%s" % k["run_id"] for k in sonuc["diger_kosular"]) + "); elle incelenmeli.")
    if kosu["slug"] is None:
        return bitir("cakisma", f"Koşu #{kosu['run_id']} konu kaydı veritabanında yok; elle incelenmeli.")
    sonuc["isci_yetkisi"] = _gecerli_onay(s, bag, kosu)
    bitir(*_durum_karari(kosu))
    if sonuc["karar"] == "kosu_suruyor" and not sonuc["isci_yetkisi"]:
        sonuc["is_var"] = False          # elle açılmış (onaysız) koşu: işçi devralmaz
        sonuc["gerekce"] += " Bu koşu işçi onayıyla açılmadığı için işçi sürdürmez."
    return sonuc


ONAY_KAPSAMI = "eleme_kapisina_kadar"


def sec(s, tarih: str | None = None) -> dict:
    """Kayıt yoksa otomatik seçim yapar (konu_secimi.otomatik_sec; kayıt varsa dokunmaz). Koşu AÇMAZ, ağ yok.
    Döner: {"sonuc": secildi|zaten_vardi|kosu_acik|hata|gorunum_hatasi, "gerekce", "plan": planla(...)}."""
    tarih = tarih or ks.hedef_tarih(s.timezone)
    once = planla(s, tarih)
    if once["karar"] != "secim_gerekli":
        # Plan/DB okunamıyorsa veya tutarsızsa seçim yazılmaz; kayıt zaten varsa dokunulmaz.
        sonuc = "zaten_vardi" if once["secim"] else ("hata" if once["insan_gerekli"] or
                                                     once["karar"] == "uygun_konu_yok" else "secilmedi")
        return {"sonuc": sonuc, "gerekce": once["gerekce"], "plan": once}
    try:
        _, yeni = ks.otomatik_sec(s, tarih)
        out = {"sonuc": "secildi" if yeni else "zaten_vardi", "gerekce": ""}
    except ks.KosuAcik as exc:
        out = {"sonuc": "kosu_acik", "gerekce": str(exc)}
    except ks.GorunumHatasi as exc:
        out = {"sonuc": "gorunum_hatasi", "gerekce": f"Seçim JSON'a kaydedildi; .md yazılamadı ({exc})."}
    except ks.SecimHatasi as exc:
        out = {"sonuc": "hata", "gerekce": str(exc)}
    out["plan"] = planla(s, tarih)
    return out


def _yetki_logu(s, run_id: int, sha: str) -> None:
    """stage_log'a worker_authorized (idempotent). Yetkinin asıl kaydı seçim bağındaki isci_onayi'dır."""
    from . import db
    with db.session(s.paths.state_db) as c:
        # Tek ifade: SQLite yazma kilidi altında kontrol + ekleme (eşzamanlı onaylarda tek satır).
        c.execute("INSERT INTO stage_log(run_id, stage, event, note, at) SELECT ?, ?, 'worker_authorized', ?, ? "
                  "WHERE NOT EXISTS (SELECT 1 FROM stage_log WHERE run_id=? AND event='worker_authorized')",
                  (run_id, Stage.PLANNED.value, f"başlatıcı onayı: seçim sha256 {sha[:12]}…, kapsam {ONAY_KAPSAMI}",
                   db.now_iso(), run_id))


def onayla(s, tarih: str, revizyon: int, sha256: str) -> dict:
    """Kullanıcının başlatıcıda gördüğü seçimi (tarih, revizyon, SHA-256) onaylar: aynı tarih kilidi altında kaydı
    yeniden okur, kimliği doğrular ve `new-run --secim` ile aynı yoldan koşu açar; bağa isci_onayi yazar.
    Çift tıklama/yeniden deneme aynı koşuya döner. Döner: {"sonuc": acildi|zaten_acik|zaten_acik_yetkisiz|
    eski_onay|cakisma|hata|gorunum_hatasi, "run_id", "gerekce"}."""
    import sqlite3
    from .cli import secim_acici
    out: dict = {"hedef_tarih": tarih, "sonuc": None, "run_id": None, "gerekce": ""}
    onay = {"kaynak": "baslatici", "kapsam": ONAY_KAPSAMI, "secim_sha256": sha256, "secim_revizyon": revizyon}
    try:
        ks.kayit_yolu(s, tarih)
        kayit, bag, yeni = ks.kosu_ac(s, tarih, secim_acici(s), beklenen=(revizyon, sha256), onay=onay)
    except ks.EskiOnay as exc:
        return dict(out, sonuc="eski_onay", gerekce=str(exc))
    except ks.GorunumHatasi as exc:
        bag, yeni = exc.kayit["kosu"], True
        out["gerekce"] = f"Koşu açıldı; seçim .md görünümü yazılamadı ({exc})."
    except ks.KosuCakismasi as exc:
        return dict(out, sonuc="cakisma", gerekce=str(exc))
    except ks.SecimHatasi as exc:
        return dict(out, sonuc="hata", gerekce=str(exc))
    except (sqlite3.Error, OSError) as exc:
        return dict(out, sonuc="hata", gerekce=f"Koşu açılamadı ({type(exc).__name__}: {exc}); aynı onay yeniden "
                    "denenince kaldığı yerden sürer.")
    out["run_id"] = bag["run_id"]
    # Yetki ve günlük yalnız planlayıcının doğruladığı koşuya: DB kimliği + klasör + tek koşu + geçerli onay.
    # Son doğrulama ve günlük yazımı aynı tarih kilidi altında: arada elle new-run başka koşu açamaz.
    try:
        with ks.tarih_kilidi(s, tarih):
            dogru = planla(s, tarih)
            if dogru["karar"] in {"cakisma", "okuma_hatasi"} or (dogru["kosu"] or {}).get("run_id") != bag["run_id"]:
                return dict(out, sonuc="cakisma",
                            gerekce="Koşu açıldı/bağlı, ancak doğrulanamadı: " + dogru["gerekce"])
            if not dogru["isci_yetkisi"]:
                return dict(out, sonuc="zaten_acik_yetkisiz",
                            gerekce=f"Seçim zaten elle koşu #{bag['run_id']} ile açılmış; işçi yetkisi verilmedi.")
            try:
                _yetki_logu(s, bag["run_id"], bag["kayit_sha256"])
            except sqlite3.Error as exc:
                out["gerekce"] = (out["gerekce"] + f" Yetki seçim kaydında; stage_log yazılamadı ({exc}), "
                                  "sonraki onay denemesi tamamlar.").strip()
    except ks.SecimHatasi as exc:
        return dict(out, sonuc="hata", gerekce=f"Koşu bağlı; son doğrulama yapılamadı ({exc}). Aynı onay yeniden "
                    "denenebilir.")
    return dict(out, sonuc="acildi" if yeni else "zaten_acik")


_HATA = {"cakisma", "okuma_hatasi", "eski_onay", "hata"}


def cmd_isci(s, args) -> int:
    if getattr(args, "calistir", False):
        sonuc = calistir(s, args.tarih)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        return {"zaten_calisiyor": 0, "is_yok": 0, "eleme_bekliyor": 0, "insan_gerekli": 2}.get(sonuc["sonuc"], 1)
    if args.onayla:
        eksik = [ad for ad, v in (("--tarih", args.tarih), ("--revizyon", args.revizyon),
                                  ("--sha256", args.sha256)) if v is None]
        if eksik:
            print(json.dumps({"sonuc": "hata", "gerekce": f"--onayla için {', '.join(eksik)} gerekli."},
                             ensure_ascii=False))
            return 1
        sonuc = onayla(s, args.tarih, args.revizyon, args.sha256)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        return {"eski_onay": 1, "hata": 1, "cakisma": 2, "gorunum_hatasi": 2}.get(sonuc["sonuc"], 0)
    if args.sec:
        sonuc = sec(s, args.tarih)
        print(json.dumps(sonuc, ensure_ascii=False, indent=2))
        return 1 if sonuc["sonuc"] == "hata" else (2 if sonuc["plan"]["karar"] in _HATA else 0)
    sonuc = planla(s, args.tarih)
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    return 2 if sonuc["karar"] in _HATA else 0


# ---------------------------------------------------------------- Faz 3: aday toplamaya kadar yürütme
@contextmanager
def _tek_ornek(yol: Path):
    """İşçinin tek örnek kilidi (OS kilidi, beklemesiz). Süreç ölünce OS bırakır; dosya silinmez. Alınamazsa False."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(yol, os.O_CREAT | os.O_RDWR)
    alindi = False
    try:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            alindi = True
        except OSError:
            pass
        yield alindi
    finally:
        if alindi:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        os.close(fd)


def _ifadeler(metin) -> list[str]:
    if isinstance(metin, list):
        parcalar = metin
    else:
        parcalar = str(metin or "").split(";")
    return [x.strip().replace('"', "") for x in parcalar if x and x.strip()]


def _bool(ifadeler: list[str]) -> str:
    """İlk ifade çekirdek; diğerleri VEYA ile bağlanır: "a" AND ("b" OR "c")."""
    t = [f'"{x}"' for x in ifadeler]
    if len(t) == 1:
        return t[0]
    return f"{t[0]} AND ({' OR '.join(t[1:])})"


ICE_UZANTILAR = (".ris", ".bib", ".csv", ".txt")


def iceaktarim_dosyalari(kok: Path, kosu: dict) -> list[tuple[str, str]]:
    """iceaktarim/<konu_id>/{wos,scopus}/ altındaki dışa aktarma dosyaları: [(göreli yol, veritabanı)]."""
    kid = str(kosu.get("konu_id") or "").strip()
    if not kid or "/" in kid or "\\" in kid or kid.startswith("."):
        return []
    out = []
    for vt in ("wos", "scopus"):
        d = kok / "iceaktarim" / kid / vt
        if d.is_dir():
            out += [(f.relative_to(kok).as_posix(), vt) for f in sorted(d.iterdir())
                    if f.is_file() and f.suffix.lower() in ICE_UZANTILAR]
    return out


def sorgular_uret(kosu: dict, dosyalar: list[tuple[str, str]] | None = None) -> str | None:
    """kosu.toml'dan kural tabanlı sorgular.toml metni (model yok). Anahtar sözcük yoksa None."""
    from .cli import _toml_deger
    en, tr = _ifadeler(kosu.get("anahtar_en")), _ifadeler(kosu.get("anahtar_tr"))
    if not en and not tr:
        return None
    yil = kosu.get("yil_araligi") or [2015, 2026]
    yil = [int(yil[0]), int(yil[1])]
    bloklar = []

    def ekle(sid, servis, dil, ifade, adet, amac, openalex=True):
        satir = ["[[sorgu]]", f"id = {_toml_deger(sid)}", f"servis = {_toml_deger(servis)}",
                 f"dil = {_toml_deger(dil)}", f"ifade = {_toml_deger(ifade)}"]
        if openalex:
            satir.append('alan = "search.title_and_abstract"')
        satir += [f"yil = {_toml_deger(yil)}", f"adet = {adet}", f"amac = {_toml_deger(amac)}"]
        bloklar.append("\n".join(satir))
    if en:
        ekle("O01", "openalex", "en", _bool(en), 50, "Çekirdek kavram + diğer anahtar ifadeler (kural tabanlı)")
        if len(en) >= 3:
            ekle("O02", "openalex", "en", " AND ".join(f'"{x}"' for x in en[:3]), 50,
                 "İlk üç anahtar ifadenin kesişimi (daraltılmış, kural tabanlı)")
        ekle("C01", "crossref", "en", " ".join(en), 20, "Crossref alternatif keşif (kural tabanlı)", openalex=False)
    if tr:
        ekle("O03", "openalex", "tr", _bool(tr), 30, "Türkçe anahtar ifadeler (kural tabanlı)")
    kuram = kosu.get("kuram") if isinstance(kosu.get("kuram"), dict) else {}
    k_en = _ifadeler(kuram.get("arama_en"))
    if k_en and en:
        # Dayanak kuramı kullanan çalışmalar: (kuram ifadeleri) AND (YZ bağlamı / çekirdek kavram).
        baglam = [x for x in en if x.casefold() not in {y.casefold() for y in k_en}][:3]
        ifade = "(" + " OR ".join(f'"{x}"' for x in k_en) + ")"
        if baglam:
            ifade += " AND (" + " OR ".join(f'"{x}"' for x in baglam) + ")"
        ekle("O04", "openalex", "en", ifade, 50, "Dayanak kuramı kullanan çalışmalar (kosu.toml [kuram].arama_en)")
    for i, (rel, vt) in enumerate(dosyalar or [], 1):
        bloklar.append("\n".join(["[[sorgu]]", f'id = "W{i:02d}"', 'servis = "dosya"', f"dosya = {_toml_deger(rel)}",
                                   f"veritabani = {_toml_deger(vt)}", f"yil = {_toml_deger(yil)}",
                                   f"amac = {_toml_deger(f'{vt.upper()} dışa aktarımı (kullanıcı); yalnız künye, üst veri OpenAlex DOI ile')}"]))
    bas = ("# Arka plan işçisi tarafından kosu.toml anahtar sözcüklerinden KURAL TABANLI üretildi (model yok).\n"
           "# Kapsam yetersizse eleme oturumunda academic-search skill'iyle genişletin.\n\n")
    return bas + "\n\n".join(bloklar) + "\n"


def _komut(*argv: str) -> tuple[int, str]:
    """Motor CLI alt komutunu süreç içinde çalıştırır (aynı doğrulamalar); çıktıyı döndürür."""
    import io
    from contextlib import redirect_stdout
    from . import cli
    buf = io.StringIO()
    try:
        with redirect_stdout(buf):
            kod = cli.main(list(argv))
    except SystemExit as exc:
        kod = exc.code if isinstance(exc.code, int) else 1
    except Exception as exc:                     # ağ/disk: işçi durur, sonraki çalıştırma kaldığı yerden sürer
        buf.write(f"{type(exc).__name__}: {exc}")
        kod = 1
    return kod, buf.getvalue()


def _iz(s, run_id: int, olay: str, not_: str) -> None:
    from . import db
    with db.session(s.paths.state_db) as c:
        db.log_stage(c, run_id, Stage.SEARCHED, olay, not_)


def _tarama_tamam(work: Path) -> tuple[bool, str, dict | None]:
    """discover sonrası: sorgular.toml'daki HER sorgu bu taramada ham yanıtla tamamlanmış mı (hata/atlama yok)?"""
    try:
        with (work / "sorgular.toml").open("rb") as fh:
            beklenen = [q["id"] for q in tomllib.load(fh).get("sorgu", [])]
        log = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return False, f"tarama dosyaları okunamadı ({type(exc).__name__})", None
    tamam = {e.get("id") for e in log.get("sorgular", []) if e.get("raw_path") and not e.get("hata")}
    eksik = [x for x in beklenen if x not in tamam]
    if not beklenen or eksik or log.get("hatalar") or not log.get("havuza_alinan"):
        neden = "; ".join(log.get("hatalar", []) + log.get("uyarilar", [])) or "havuz boş"
        return False, f"tamamlanmayan sorgular: {', '.join(eksik) or '-'} ({neden})", log
    return True, "", log


def _dogrulama_tamam(work: Path) -> tuple[bool, str]:
    try:
        dl = json.loads((work / "tarama_kaydi.json").read_text(encoding="utf-8")).get("dogrulama") or {}
    except (OSError, ValueError) as exc:
        return False, f"tarama_kaydi.json okunamadı ({type(exc).__name__})"
    if not dl.get("bitis") or dl.get("hatalar"):
        return False, "; ".join(dl.get("hatalar", [])) or "doğrulama tamamlanmadı"
    return True, ""


def calistir(s, tarih: str | None = None) -> dict:
    """Yetkili koşuyu aday toplamaya (searched) kadar yürütür; eleme kapısında durur. Tekrar çalıştırma güvenli:
    tamamlanan sorgular önbellekten gelir, aşama yalnız kanıtla ilerler. Döner: {"sonuc", "run_id", "gerekce",
    "plan"}; sonuc: eleme_bekliyor | is_yok | zaten_calisiyor | tarama_hatasi | hata."""
    tarih = tarih or ks.hedef_tarih(s.timezone)
    out: dict = {"hedef_tarih": tarih, "sonuc": None, "run_id": None, "gerekce": ""}
    with _tek_ornek(s.paths.state_db.parent / "isci.kilit") as alindi:
        if not alindi:
            return dict(out, sonuc="zaten_calisiyor", gerekce="Başka bir işçi çalışıyor.", plan=None)
        try:
            # Tarih kilidi tarama boyunca tutulur: aynı tarihe elle koşu açılamaz/seçim değiştirilemez
            # (elle komut 10 sn bekleyip anlaşılır bir hatayla durur).
            with ks.tarih_kilidi(s, tarih):
                return _calistir_kilitli(s, tarih, out)
        except ks.SecimHatasi as exc:
            return dict(out, sonuc="hata", gerekce=f"Tarih kilidi alınamadı ({exc}).", plan=None)


def _calistir_kilitli(s, tarih: str, out: dict) -> dict:
    p = planla(s, tarih)
    out["plan"] = p
    if p["karar"] == "eleme_bekliyor":
        return dict(out, sonuc="eleme_bekliyor", run_id=p["kosu"]["run_id"], gerekce=p["gerekce"])
    if p["insan_gerekli"] and p["karar"] != "kosu_suruyor":
        return dict(out, sonuc="insan_gerekli", gerekce=f"{p['karar']}: {p['gerekce']}")
    if not (p["karar"] == "kosu_suruyor" and p["isci_yetkisi"] and p["is_var"]):
        return dict(out, sonuc="is_yok", gerekce=p["gerekce"])
    rid = p["kosu"]["run_id"]
    out["run_id"] = rid
    work = Path(p["kosu"]["work_dir"])
    rid_s = str(rid)
    if p["kosu"]["stage"] == Stage.PLANNED:
        sq = work / "sorgular.toml"
        if not sq.exists():
            try:
                with (work / "kosu.toml").open("rb") as fh:
                    kosu = tomllib.load(fh)
            except (OSError, ValueError) as exc:
                return dict(out, sonuc="hata", gerekce=f"kosu.toml okunamadı ({type(exc).__name__}).")
            metin = sorgular_uret(kosu, iceaktarim_dosyalari(s.root, kosu))
            if metin is None:
                return dict(out, sonuc="hata", gerekce="kosu.toml'da anahtar sözcük yok; sorgu üretilemedi. "
                            "sorgular.toml'u academic-search skill'iyle yazın.")
            tmp = sq.with_name(".sorgular.toml.tmp")
            tmp.write_text(metin, encoding="utf-8", newline="\n")
            os.replace(tmp, sq)
            _iz(s, rid, "worker_queries", "sorgular.toml kosu.toml anahtar sözcüklerinden kural tabanlı üretildi")
        kod, cikti = _komut("discover", rid_s)
        tamam, neden, log = _tarama_tamam(work)
        if kod != 0 or not tamam:
            return dict(out, sonuc="tarama_hatasi", gerekce=(
                f"Tarama tamamlanmadı (çıkış {kod}): {neden or cikti.strip()[-300:]}. Tekrar çalıştırma "
                "tamamlanan sorguları önbellekten kullanır."))
        kod, cikti = _komut("enrich", rid_s)
        tamam, neden = _dogrulama_tamam(work)
        if kod != 0 or not tamam or not (work / "adaylar.json").exists():
            return dict(out, sonuc="tarama_hatasi", gerekce=f"Zenginleştirme tamamlanmadı: {neden or cikti.strip()[-300:]}. "
                        "Tekrar çalıştırma eksikleri yeniden dener.")
        ara = planla(s, tarih)               # ilerletmeden önce durum hâlâ aynı mı?
        if ara["karar"] != "kosu_suruyor" or (ara["kosu"] or {}).get("run_id") != rid or not ara["isci_yetkisi"]:
            return dict(out, sonuc="insan_gerekli", plan=ara, gerekce=f"Durum değişti: {ara['karar']} — {ara['gerekce']}")
        kod, cikti = _komut("advance", rid_s, "searched", "--note",
                            f"arka plan işçisi: {log.get('havuza_alinan')} aday, {log.get('istek_sayisi')} istek")
        if kod != 0:
            return dict(out, sonuc="hata", gerekce=f"searched aşaması kapatılamadı: {cikti.strip()[-300:]}")
    son = planla(s, tarih)
    out["plan"] = son
    if son["karar"] != "eleme_bekliyor":
        return dict(out, sonuc="hata", gerekce=f"Beklenmeyen durum: {son['karar']} — {son['gerekce']}")
    return dict(out, sonuc="eleme_bekliyor", gerekce=son["gerekce"])
