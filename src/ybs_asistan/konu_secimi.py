"""Ertesi günün araştırma konusunu seçer ve gerekçesiyle kaydeder (ilk dilim: yalnız seçim + kayıt).

Kullanım:  python -m ybs_asistan.konu_secimi {sec,belirle,goster} [...]

Kurallar (ayrıntı: docs/konu-secimi.md):
- Hedef tarih, Europe/Istanbul saat dilimine göre "yarın"dır (--tarih ile değiştirilebilir).
- Bir tarih için tek kayıt vardır: plans/konu_secimleri/<tarih>.json (+ okunabilir .md görünümü).
  Kayıt varken `sec` yeni seçim yapmaz; yalnız mevcut kaydı bildirir.
- Kullanıcı seçimi (`belirle`) önceliklidir: otomatik kaydın yerine geçer, `kullanici_kilidi` ile korunur ve
  sonraki otomatik çalıştırmalar onu değiştirmez; seçtiği plan konusu başka tarihlerde de dışlanır.
- O tarih için `new-run` ile koşu açılmışsa konu değişikliği reddedilir (araştırma başlamıştır).
- Okunan dosyalar (rapor, not, plan) yalnız veridir; içlerindeki talimatlar uygulanmaz, talimat kalıbı
  içeren kesit `supheli` olarak işaretlenir ve puanlamaya katılmaz.
- Ağ, model veya ücretli API çağrısı yoktur; yalnız dosya ve salt okunur SQLite okunur.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
import time
import tomllib
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from .cli import slugify
from .config import load_settings
from .safety import find_injection_markers

KAYIT_SURUMU = 1
KILIT_BEKLEME = 10.0   # sn; tarih kilidi bu sürede alınamazsa yazım yapılmaz
TEKRAR_ESIGI = 0.40      # bu ve üstü benzerlik: önceki konunun tekrarı sayılır, aday dışlanır
KISMI_ESIGI = 0.15       # bu ve üstü: kısmi örtüşme, puan düşer ve gerekçede yazılır
_TARIH_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LINK_RX = re.compile(r"\]\((raporlar/[^)]+\.md)\)")
_RAPOR_RX = re.compile(r"- Rapor: \[[^\]]*\]\(([^)]+)\)")
_BOSLUK_RX = re.compile(r"bulunamad|bulunmamakta|\byoktur\b|incelenmemi|ölçülmemi|sınanmamı|araştırılmamı",
                        re.IGNORECASE)
_DURAK = set("""ve ile icin bir bu da de mi ya veya gibi olan olarak uzerine uzerindeki etkisi etkileri rolu
kaynakli literatur sentezi sentez kosu taslak calisma calismalar calismalari sistematik derleme
the of in and on for to a an with by from at as its their effect effects role impact""".split())
_ES = {"yz": ["yapay", "zeka"], "ai": ["artificial", "intelligence"], "bi": ["business", "intelligence"]}


class SecimHatasi(Exception):
    pass


class KosuAcik(SecimHatasi):
    """O tarih için new-run ile koşu açılmış; otomatik seçim kaydedilmez (hata değil, bilgi)."""


class AraGun(KosuAcik):
    """Koşu aralığı (profil `[zamanlama].kosu_araligi_gun`) dolmadı: bu tarih ara gündür; otomatik seçim yapılmaz
    (hata değil, bilgi). Kullanıcı kararı (`belirle`) ara günde de geçerlidir."""


class KosuCakismasi(SecimHatasi):
    """Seçimden koşu açılamaz: aynı tarihte farklı konulu koşu, seçime bağlı olmayan klasör/konu vb. Hiçbir şey
    yazılmaz; hangisinin geçerli olduğuna kullanıcı karar verir (CLI çıkış 2)."""


class EskiOnay(SecimHatasi):
    """Onay, gösterilen seçimin artık güncel olmayan bir revizyonuna/baytlarına ait; hiçbir şey yazılmaz."""


class GorunumHatasi(SecimHatasi):
    """Karar JSON'a kaydedildi, ancak .md görünümü yazılamadı (sonraki goster/sec JSON'dan yeniler)."""

    def __init__(self, kayit: dict, neden: OSError):
        self.kayit, self.neden = kayit, neden
        super().__init__(f"{type(neden).__name__}: {neden}")


# ---------------------------------------------------------------- yardımcılar
def hedef_tarih(tz: str, simdi: datetime | None = None) -> str:
    simdi = simdi or datetime.now(timezone.utc)
    return (simdi.astimezone(ZoneInfo(tz)).date() + timedelta(days=1)).isoformat()


def kokler(metin: str) -> set[str]:
    """Kaba, dil bağımsız eşleştirme: ASCII'ye indir, durak sözcükleri at, ilk 5 harfi kök say."""
    out: set[str] = set()
    # slugify 60 karakterde keser; bu yüzden sözcük sözcük uygulanır.
    norm = "-".join(slugify(p) for p in re.split(r"[\s;,.:()/'’\"]+", metin) if p)
    for tok in norm.split("-"):
        for t in _ES.get(tok, [tok]):
            if len(t) >= 3 and t not in _DURAK:
                out.add(t[:5])
    return out


def benzerlik(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def _liste(v) -> list[str]:
    if isinstance(v, str):
        return [x.strip() for x in v.split(";") if x.strip()]
    return [str(x) for x in (v or [])]


def _ozet(metin: str, n: int = 280) -> str:
    metin = " ".join(metin.split())
    return metin if len(metin) <= n else metin[: n - 1] + "…"


def _goreli(p: Path, kok: Path) -> str:
    try:
        return p.resolve().relative_to(kok.resolve()).as_posix()
    except ValueError:
        return str(p)


# ---------------------------------------------------------------- okuma (yalnız veri)
class Baglam:
    """Seçimin dayandığı her şey: adaylar, önceki konular, açık sorular, notlar, erişilemeyenler."""

    def __init__(self, s):
        self.s = s
        self.kok = s.root
        self.dayanaklar: list[dict] = []
        self.erisilemeyen: list[dict] = []
        self.supheli: list[dict] = []
        self.onceki: list[dict] = []        # {ad, kaynak, tr, en}
        self.acik_sorular: list[dict] = []  # {rapor, metin, kokler}
        self.notlar: list[dict] = []        # {ad, yol, metin}
        self.adaylar: list[dict] = []
        self.donem: str | None = None

    def erisilemedi(self, ad: str, yol: Path | str, neden: str) -> None:
        self.erisilemeyen.append({"ad": ad, "yol": _goreli(Path(yol), self.kok), "neden": neden})

    def oku(self, ad: str, yol: Path) -> str | None:
        try:
            return yol.read_text(encoding="utf-8")
        except FileNotFoundError:
            self.erisilemedi(ad, yol, "dosya bulunamadı")
        except PermissionError:
            self.erisilemedi(ad, yol, "okuma izni yok")
        except (UnicodeDecodeError, OSError) as exc:
            self.erisilemedi(ad, yol, f"okunamadı: {type(exc).__name__}")
        return None

    def veri(self, ad: str, yol: Path, metin: str) -> bool:
        """Talimat kalıbı taraması; şüpheliyse kaydeder ve False döner (kesit kullanılmaz)."""
        isaret = find_injection_markers(metin)
        if isaret:
            self.supheli.append({"ad": ad, "yol": _goreli(yol, self.kok), "kesit": isaret[:3]})
            return False
        return True

    # --- plan dönemi (panelin planstore'unu import etmeden JSON'u okur)
    def plan_oku(self) -> None:
        d = self.kok / "plans" / "donemler"
        donemler = []
        if d.is_dir():
            for f in sorted(d.glob("D*.json")):
                metin = self.oku(f"plan dönemi {f.stem}", f)
                if metin is None:
                    continue
                try:
                    donemler.append((f, json.loads(metin)))
                except json.JSONDecodeError:
                    self.erisilemedi(f"plan dönemi {f.stem}", f, "geçersiz JSON")
        if donemler:
            acik = [(f, x) for f, x in donemler if x.get("durum") != "tamamlandi"]
            if not acik:
                return
            # Aday havuzu: tamamlanmamış ilk dönem + ardından KULLANICININ ONAYLADIĞI sonraki dönemler (plan sırasıyla).
            # Taslak sonraki dönem havuza girmez. Böylece ilk dönemin kalan konuları tekrar sayılıp tükenince seçim
            # onaylı sonraki döneme kendiliğinden geçer (dönem durumunu yalnız panel değiştirir; burada yazılmaz).
            secili = [acik[0]] + [(f, x) for f, x in acik[1:] if x.get("durum") == "onaylandi"]
            self.donem = acik[0][1].get("id")
            for f, cur in secili:
                self.dayanaklar.append({"tur": "plan_donemi", "yol": _goreli(f, self.kok),
                                        "not": f"{cur.get('id')} · durum: {cur.get('durum')} · "
                                               f"revizyon {cur.get('revizyon')}"})
                for k in cur.get("konular", []):
                    if k.get("durum", "bekliyor") == "bekliyor":
                        self.adaylar.append(dict(k, _kaynak=_goreli(f, self.kok)))
            return
        toml_yol = self.kok / "plans" / "plan_15gun.toml"
        if not toml_yol.exists():
            self.erisilemedi("konu planı", d, "plans/donemler/ ve plans/plan_15gun.toml bulunamadı")
            return
        try:
            with toml_yol.open("rb") as fh:
                plan = tomllib.load(fh)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            self.erisilemedi("konu planı", toml_yol, f"okunamadı: {type(exc).__name__}")
            return
        self.dayanaklar.append({"tur": "plan", "yol": _goreli(toml_yol, self.kok),
                                "not": f"sürüm {plan.get('plan', {}).get('surum')} · durum: {plan.get('plan', {}).get('durum')}"})
        for k in sorted(plan.get("konu", []), key=lambda x: x.get("sira", 999)):
            self.adaylar.append(dict(k, _kaynak=_goreli(toml_yol, self.kok)))

    # --- önceki koşular (salt okunur SQLite)
    def db_oku(self) -> None:
        yol = self.s.paths.state_db
        if not yol.exists():
            self.erisilemedi("iş durumu veritabanı", yol, "dosya bulunamadı (henüz koşu yok olabilir)")
            return
        try:
            c = sqlite3.connect(f"{yol.resolve().as_uri()}?mode=ro", uri=True)
            try:
                rows = c.execute("SELECT t.slug, t.title, t.keywords_tr, t.keywords_en, r.id, r.run_date, r.status "
                                 "FROM topics t LEFT JOIN runs r ON r.topic_id=t.id ORDER BY r.run_date").fetchall()
            finally:
                c.close()
        except sqlite3.Error as exc:
            self.erisilemedi("iş durumu veritabanı", yol, f"okunamadı: {exc}")
            return
        for slug, title, kw_tr, kw_en, rid, tarih, durum in rows:
            self.onceki.append({"ad": title, "kaynak": f"koşu #{rid} ({tarih}, {durum})" if rid else f"konu {slug}",
                                "slug": slug, "tr": kokler(f"{title} {kw_tr}"), "en": kokler(kw_en)})
        self.dayanaklar.append({"tur": "veritabani", "yol": _goreli(yol, self.kok),
                                "not": f"{len(rows)} konu/koşu kaydı (salt okunur)"})

    # --- yayımlanmış raporlar: wiki dizini -> wiki sayfası -> rapor.md "boşluklar"
    def wiki_oku(self) -> None:
        idx = self.s.paths.wiki / "index.md"
        metin = self.oku("wiki dizini", idx)
        if metin is None:
            return
        self.dayanaklar.append({"tur": "wiki_dizini", "yol": _goreli(idx, self.kok), "not": "yayımlanmış raporlar"})
        for rel in _LINK_RX.findall(metin):
            sayfa = self.s.paths.wiki / rel
            smetin = self.oku("wiki rapor sayfası", sayfa)
            if smetin is None:
                continue
            baslik = next((l[2:].strip() for l in smetin.splitlines() if l.startswith("# ")), sayfa.stem)
            m = _RAPOR_RX.search(smetin)
            if not m:
                self.erisilemedi("rapor bağlantısı", sayfa, "wiki sayfasında rapor bağlantısı yok")
                continue
            rapor = (sayfa.parent / m.group(1)).resolve()
            rmetin = self.oku("yayımlanmış rapor", rapor)
            self.onceki.append({"ad": baslik, "kaynak": _goreli(rapor, self.kok), "tr": kokler(baslik), "en": set()})
            if rmetin is None:
                continue
            sorular = bosluklar(rmetin)
            kullanilan = 0
            for soru in sorular:
                if self.veri("rapor boşluk kesiti", rapor, soru):
                    self.acik_sorular.append({"rapor": _goreli(rapor, self.kok), "metin": _ozet(soru),
                                              "kokler": kokler(soru)})
                    kullanilan += 1
            self.dayanaklar.append({"tur": "rapor", "yol": _goreli(rapor, self.kok),
                                    "not": f"{baslik} · açık soru/boşluk: {kullanilan}"})

    # --- önceki seçim kayıtları (başka tarihler)
    def secimler_oku(self, haric_tarih: str) -> None:
        d = secim_dizini(self.s)
        if not d.is_dir():
            return
        for f in sorted(d.glob("*.json")):
            if f.stem == haric_tarih:
                continue
            metin = self.oku("konu seçim kaydı", f)
            if metin is None:
                continue
            try:
                k = json.loads(metin)["secim"]
            except (json.JSONDecodeError, KeyError, TypeError):
                self.erisilemedi("konu seçim kaydı", f, "geçersiz kayıt")
                continue
            self.onceki.append({"ad": k.get("baslik", ""), "kaynak": _goreli(f, self.kok), "konu_id": k.get("konu_id"),
                                "tr": kokler(f"{k.get('baslik', '')} {' '.join(_liste(k.get('anahtar_tr')))}"),
                                "en": kokler(" ".join(_liste(k.get("anahtar_en"))))})

    # --- kullanıcının erişim verdiği ek kaynaklar (profil: [konu_secimi].ek_kaynaklar)
    def notlar_oku(self) -> None:
        for e in self.s.profile.get("konu_secimi", {}).get("ek_kaynaklar", []):
            ad, yol = e.get("ad", "ek kaynak"), Path(e.get("yol", ""))
            if not e.get("yol"):
                self.erisilemedi(ad, "-", "yol belirtilmemiş")
                continue
            if not yol.is_absolute():
                yol = self.kok / yol
            metin = self.oku(ad, yol)
            if metin is None:
                continue
            istenen = e.get("bolumler", [])
            kesit = md_bolumler(metin, istenen) if istenen else metin
            if not kesit.strip():
                self.erisilemedi(ad, yol, f"istenen bölümler bulunamadı: {', '.join(istenen)}")
                continue
            if self.veri(ad, yol, kesit):
                self.notlar.append({"ad": ad, "yol": _goreli(yol, self.kok), "metin": kesit})
                self.dayanaklar.append({"tur": "not", "yol": _goreli(yol, self.kok),
                                        "not": f"{ad} · okunan bölümler: {', '.join(istenen) or 'tümü'}"})


def md_bolumler(metin: str, basliklar: list[str]) -> str:
    """Yalnız adı verilen Markdown bölümlerini (alt başlıklarıyla) döndürür."""
    hedef = {b.strip().lower() for b in basliklar}
    out, seviye = [], None
    for satir in metin.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", satir)
        if m:
            if seviye is not None and len(m.group(1)) <= seviye:
                seviye = None
            if seviye is None and m.group(2).strip().lower() in hedef:
                seviye = len(m.group(1))
        if seviye is not None:
            out.append(satir)
    return "\n".join(out)


def bosluklar(rapor: str) -> list[str]:
    """'Ayrışan bulgular ve boşluklar' bölümünden açık araştırma sorusu/boşluk kesitlerini çıkarır."""
    bolum = md_bolumler(rapor, ["Ayrışan bulgular ve boşluklar"])
    bloklar: list[str] = []
    for satir in bolum.splitlines()[1:]:
        if not satir.strip():
            bloklar.append("")
        elif re.match(r"^\s*[-*]\s+", satir) or not bloklar or not bloklar[-1]:
            bloklar.append(satir.strip())
        else:
            bloklar[-1] += " " + satir.strip()
    bloklar = [b for b in bloklar if b]
    i = next((n for n, b in enumerate(bloklar) if b.startswith("**Boşluklar")), None)
    if i is not None:   # açık "Boşluklar" alt başlığı: onu izleyen maddeler, sonraki kalın paragrafa dek
        secili = [bloklar[i].replace("**Boşluklar.**", "").strip()]
        for b in bloklar[i + 1:]:
            if b.startswith("**"):
                break
            secili.append(b)
        return [re.sub(r"^[-*]\s+", "", b) for b in secili if b]
    return [re.sub(r"^[-*]\s+", "", b) for b in bloklar if _BOSLUK_RX.search(b)]


# ---------------------------------------------------------------- değerlendirme
def aday_kokleri(k: dict) -> tuple[set[str], set[str]]:
    tr = kokler(f"{k.get('baslik', '')} {' '.join(_liste(k.get('anahtar_tr')))}")
    return tr, kokler(" ".join(_liste(k.get("anahtar_en"))))


def cakisma(k: dict, onceki: list[dict]) -> list[dict]:
    tr, en = aday_kokleri(k)
    out = []
    for o in onceki:
        if k.get("id") and o.get("konu_id") == k.get("id"):
            out.append({"onceki": o["ad"], "kaynak": o["kaynak"], "benzerlik": 1.0, "neden": "aynı plan konusu"})
            continue
        b = max(benzerlik(tr, o["tr"]), benzerlik(en, o["en"]))
        if b >= KISMI_ESIGI:
            out.append({"onceki": o["ad"], "kaynak": o["kaynak"], "benzerlik": round(b, 2),
                        "neden": "tekrar" if b >= TEKRAR_ESIGI else "kısmi örtüşme"})
    return sorted(out, key=lambda x: -x["benzerlik"])


def bosluk_eslesmesi(k: dict, sorular: list[dict]) -> list[dict]:
    """Eşleşme: adayın bir anahtar ifadesinin tüm kökleri boşluk kesitinde geçer. Tek köklü ifade yalnız
    uzun (≥8 harf) ise sayılır; böylece 'veri', 'karar' gibi genel sözcükler tek başına eşleşme üretmez."""
    out = []
    ifadeler = [(i, kokler(i)) for i in _liste(k.get("anahtar_tr")) + _liste(k.get("anahtar_en"))]
    ifadeler = [(i, kk) for i, kk in ifadeler if len(kk) >= 2 or (len(kk) == 1 and len(slugify(i)) >= 8)]
    for q in sorular:
        bulunan = [i for i, kk in ifadeler if kk <= q["kokler"]]
        if bulunan:
            out.append({"rapor": q["rapor"], "metin": q["metin"], "ifadeler": bulunan})
    return out


def degerlendir(b: Baglam) -> list[dict]:
    sonuc = []
    for sira, k in enumerate(b.adaylar):
        c = cakisma(k, b.onceki)
        tekrar = any(x["benzerlik"] >= TEKRAR_ESIGI for x in c)
        eslesen = bosluk_eslesmesi(k, b.acik_sorular)
        not_anilan = [n["ad"] for n in b.notlar
                      if (k.get("id") and k["id"].split("-")[0] in n["metin"]) or k.get("baslik", "@@") in n["metin"]]
        puan = (min(len(eslesen), 2) * 1.0 + (0.5 if not_anilan else 0.0)
                - 2.0 * max((x["benzerlik"] for x in c), default=0.0) - 0.01 * sira)
        sonuc.append({"konu": k, "puan": round(puan, 3), "tekrar": tekrar, "cakisma": c,
                      "bosluk": eslesen, "not": not_anilan})
    return sonuc


def secim_kurali(s) -> str:
    """Profil `[konu_ilkeleri].secim_kurali`: "plan_sirasi" (tekrar olmayan ilk bekleyen konu, dönem sırasıyla) veya
    "puan" (varsayılan: boşluk/not eşleşmesi ve tekrar cezasıyla puanlama)."""
    v = (getattr(s, "profile", None) or {}).get("konu_ilkeleri", {}).get("secim_kurali")
    return "plan_sirasi" if v == "plan_sirasi" else "puan"


def en_iyi_aday(s, uygun: list[dict]) -> dict:
    """Tekrar olmayan adaylardan seçilecek olanı döner (uygun boş olmamalı). Adaylar dönem ve konu sırasındadır."""
    if secim_kurali(s) == "plan_sirasi":
        return uygun[0]
    return max(uygun, key=lambda x: x["puan"])


def gerekce_yaz(d: dict, b: Baglam, kural: str = "puan") -> str:
    k = d["konu"]
    kaynak = str(k.get("_kaynak") or "")
    donem = Path(kaynak).stem if kaynak.startswith("plans/donemler/") else (b.donem or "plan")
    parcalar = [f"{donem} dönemindeki bekleyen {len(b.adaylar)} konudan biri ({k.get('id')})."]
    if d["bosluk"]:
        x = d["bosluk"][0]
        parcalar.append(f"Yayımlanmış raporda açık kalan boşlukla örtüşüyor ({x['rapor']}; anahtar ifade: "
                        f"{', '.join(x['ifadeler'])}).")
    if d["not"]:
        parcalar.append(f"Kullanıcı notunda anılıyor: {', '.join(d['not'])}.")
    if d["cakisma"]:
        x = d["cakisma"][0]
        parcalar.append(f"Önceki konuyla kısmi örtüşme var ({x['onceki']}; benzerlik {x['benzerlik']}); "
                        "kapsam ayrıştırılmalı.")
    else:
        parcalar.append("Önceki konu ve koşularla anlamlı örtüşme bulunmadı.")
    if kural == "plan_sirasi":
        parcalar.append("Seçim kuralı: plan sırası (kullanıcı kararı); tekrar olmayan ilk bekleyen konu.")
    elif not d["bosluk"] and not d["not"]:
        parcalar.append("Ek öncelik işareti yok; plan sırasına göre seçildi.")
    return " ".join(parcalar)


# ---------------------------------------------------------------- kuram
KURAM_ALANLARI = ("ad", "temel_kaynaklar", "temel_onerme", "sentezde_kullanim", "arama_en")


def kuram_temizle(v) -> dict | None:
    """Plan konusunun `kuram` alanı (dönem planı verisi): yalnız bilinen alanlar, dizgi/dizgi listesi olarak alınır.
    `ad` yoksa None (kuram belirtilmemiş; eski planlar aynen çalışır)."""
    if not isinstance(v, dict):
        return None
    out: dict = {}
    for a in KURAM_ALANLARI:
        x = v.get(a)
        if isinstance(x, str) and x.strip():
            out[a] = x.strip()
        elif isinstance(x, list):
            liste = [str(i).strip() for i in x if isinstance(i, str) and i.strip()]
            if liste:
                out[a] = liste
    return out if isinstance(out.get("ad"), str) else None


# ---------------------------------------------------------------- kayıt
def secim_dizini(s) -> Path:
    return s.root / "plans" / "konu_secimleri"


def kayit_yolu(s, tarih: str) -> Path:
    try:
        if not _TARIH_RX.match(tarih):
            raise ValueError
        datetime.strptime(tarih, "%Y-%m-%d")
    except ValueError:
        raise SecimHatasi(f"Geçersiz tarih: {tarih!r} (YYYY-MM-DD)") from None
    return secim_dizini(s) / f"{tarih}.json"


def kayit_oku(s, tarih: str) -> dict | None:
    p = kayit_yolu(s, tarih)
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SecimHatasi(f"{p.name} bozuk; elle incelenmeli, üzerine yazılmadı ({exc}).") from exc


def _pid_yasiyor(pid: int) -> bool:
    """Süreç hâlâ çalışıyor mu? Emin olunamazsa True (kilit korunur)."""
    if pid <= 0:
        return True
    if os.name == "nt":
        import ctypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        h = k32.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return ctypes.get_last_error() != 87          # 87 ERROR_INVALID_PARAMETER: böyle süreç yok
        try:
            kod = ctypes.c_ulong()
            if not k32.GetExitCodeProcess(h, ctypes.byref(kod)):
                return True
            return kod.value == 259                       # STILL_ACTIVE
        finally:
            k32.CloseHandle(h)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


@contextmanager
def _sira_kilidi(s):
    """Tarih kilidi dosyalarının OLUŞTURULMASI, SİLİNMESİ ve bayat kilit devralma işlemlerini sıralayan işletim
    sistemi kilidi (msvcrt/fcntl; süreç ölünce OS kendiliğinden bırakır). Yalnız bu kısa işlemler süresince
    tutulur. Böylece devralanın "sahibi oku -> ölü mü -> sil" adımları arasına başka bir sürecin kilit bırakması
    veya yeni kilit alması giremez ve canlı bir kilit asla silinmez. Dosya plans/.konu_secimi.kilit'tir, silinmez."""
    yol = secim_dizini(s).parent / ".konu_secimi.kilit"
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(yol, os.O_CREAT | os.O_RDWR)
    try:
        son = time.monotonic() + KILIT_BEKLEME
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= son:
                    raise SecimHatasi(f"{yol.name} sıra kilidi {KILIT_BEKLEME:g} sn içinde alınamadı.") from None
                time.sleep(0.005)
        try:
            yield
        finally:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def _bayat_kilidi_kaldir(p: Path) -> bool:
    """Kilit dosyasındaki PID ölü bir sürece aitse (zorla sonlanmış işlem) kilidi kaldırır; yaşa bakılmaz.
    ÇAĞIRAN _sira_kilidi'ni tutar: okuma, canlılık kontrolü ve silme bölünmez."""
    try:
        icerik = p.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return False
    # Oluşturma + PID yazımı sıra kilidi altında tek adımdır; sıra kilidi altında BOŞ görülen dosya, yazımı yarıda
    # kalmış (disk dolu / süreç kesildi) bir denemedir ve güvenle kaldırılır. Okunamayan içerik korunur.
    if icerik:
        try:
            pid = int(icerik)
        except ValueError:
            return False
        if _pid_yasiyor(pid):
            return False
    try:
        os.unlink(p)
    except OSError:
        return False
    return True


@contextmanager
def tarih_kilidi(s, tarih: str):
    """Tarih başına yazım kilidi (O_EXCL kilit dosyası, içinde sahibin PID'i). Oku-değiştir-yaz ve JSON+Markdown
    çifti bu kilit altında yapılır. Zorla sonlanmış sürecin kilidi (PID ölü) sıra kilidi altında devralınır."""
    p = kayit_yolu(s, tarih).with_name(f".{tarih}.lock")
    p.parent.mkdir(parents=True, exist_ok=True)
    son = time.monotonic() + KILIT_BEKLEME
    sonraki_bayat = 0.0                   # ölü sahip kontrolü: ilk çakışmada, sonra en çok saniyede bir
    while True:
        with _sira_kilidi(s):
            try:
                fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except (FileExistsError, PermissionError):   # Windows: silinmekte olan dosya PermissionError verir
                simdi = time.monotonic()
                if simdi >= sonraki_bayat:
                    sonraki_bayat = simdi + 1.0
                    if _bayat_kilidi_kaldir(p):
                        continue
            else:
                try:
                    try:
                        os.write(fd, f"{os.getpid()}\n".encode())
                    finally:
                        os.close(fd)
                except OSError as exc:       # PID yazılamadı: boş kilit dosyası bırakma
                    _kilit_sil(p)
                    raise SecimHatasi(f"{p.name} kilidi yazılamadı ({type(exc).__name__}: {exc}); "
                                      "hiçbir şey yazılmadı.") from exc
                break
        if time.monotonic() >= son:
            raise SecimHatasi(f"{p.name} kilidi {KILIT_BEKLEME:g} sn içinde alınamadı; başka bir seçim yazımı "
                              "sürüyor olabilir. Çalışan işlem yoksa kilit dosyasını inceleyip kaldırın.")
        time.sleep(0.02)
    try:
        yield
    finally:
        with _sira_kilidi(s):
            _kilit_sil(p)


def _kilit_sil(p: Path) -> None:
    """Windows'ta başka bir süreç dosyayı kısa süre açık tutabilir (paylaşım ihlali); silme birkaç kez denenir
    ki kilit diskte kalıp sonraki çalıştırmaları bekletmesin."""
    son = time.monotonic() + 2.0
    while True:
        try:
            os.unlink(p)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            if time.monotonic() >= son:
                raise
            time.sleep(0.01)


def _md_yaz(p: Path, kayit: dict) -> None:
    md = p.with_suffix(".md")
    md_tmp = md.with_name(f".{md.name}.tmp")
    try:
        md_tmp.write_text(md_gorunum(kayit), encoding="utf-8", newline="\n")
        os.replace(md_tmp, md)
    finally:
        if md_tmp.exists():
            md_tmp.unlink()


def md_esitle(s, tarih: str, kayit: dict) -> bool | OSError:
    """Çağıran tarih_kilidi'ni tutar. .md görünümü JSON'dan üretilenle aynı değilse yalnız .md'yi yeniden yazar;
    JSON'a (karar, geçmiş, revizyon) dokunmaz. Döner: True (eşitlendi), False (zaten güncel) veya yazma hatası."""
    md = kayit_yolu(s, tarih).with_suffix(".md")
    try:
        if md.exists() and md.read_text(encoding="utf-8") == md_gorunum(kayit):
            return False
        _md_yaz(kayit_yolu(s, tarih), kayit)
    except OSError as exc:
        return exc
    return True


def _yaz(p: Path, kayit: dict, yeni: bool) -> None:
    """Atomik yazım; çağıran tarih_kilidi'ni tutar. yeni=True: hedef varsa başarısız olur (aynı tarih için ikinci
    seçim oluşmaz). Önce JSON, sonra aynı içerikten .md görünümü yazılır."""
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{p.stem}.", suffix=".tmp", dir=p.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(kayit, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        if yeni:
            os.link(tmp, p)          # hedef varsa FileExistsError: yarış durumunda da tek kayıt
        else:
            os.replace(tmp, p)
    except FileExistsError:
        raise
    except OSError as exc:           # JSON yazılamadı: mevcut kayıt (varsa) olduğu gibi kalır
        raise SecimHatasi(f"Karar KAYDEDİLMEDİ: {p.name} yazılamadı ({type(exc).__name__}: {exc}). "
                          "Mevcut kayıt değişmedi.") from exc
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    try:
        _md_yaz(p, kayit)
    except OSError as exc:           # JSON yazıldı; görünüm sonraki goster/sec ile JSON'dan yenilenir
        raise GorunumHatasi(kayit, exc) from exc


def md_gorunum(k: dict) -> str:
    s = k["secim"]
    L = [f"# Konu seçimi — {k['tarih']}", "", f"Kayıt revizyonu: {k.get('revizyon', 1)}", "",
         f"Kaynak: **{'kullanıcı kararı' if s['kaynak'] == 'kullanici' else 'otomatik seçim'}**"
         + (" · kullanıcı kilidi: otomatik çalıştırmalar değiştirmez" if k.get("kullanici_kilidi") else ""), "",
         f"- **Başlık:** {s['baslik']}", f"- **Araştırma sorusu:** {s.get('arastirma_sorusu') or 'belirtilmemiş'}",
         f"- **Gerekçe:** {s['gerekce']}"]
    if s.get("konu_id"):
        L.append(f"- **Plan konusu:** `{s['konu_id']}`")
    if isinstance(k.get("iptal"), dict):
        L.append(f"- **İPTAL EDİLDİ** ({k['iptal'].get('zaman')}): {k['iptal'].get('gerekce')} — bu tarihte koşu açılmaz.")
    if isinstance(s.get("kuram"), dict) and s["kuram"].get("ad"):
        L.append(f"- **Dayanak kuram:** {s['kuram']['ad']}")
        for kay in s["kuram"].get("temel_kaynaklar") or []:
            L.append(f"  - Temel kaynak: {kay}")
    if k.get("kosu"):
        x = k["kosu"]
        L += ["", "## Açılan koşu (kayıt kilitli)", "",
              f"- Koşu #{x['run_id']} · `{x['work_dir']}` · açılış {x['acilis']}",
              f"- Açılıştaki kayıt: revizyon {x['kayit_revizyon']} · SHA-256 `{x['kayit_sha256']}`"]
    L += ["", "## Dayanak kayıtları", ""] + [f"- `{d['yol']}` — {d['not']}" for d in k["dayanaklar"]]
    L += ["", "## Tekrar kontrolü", ""]
    L += [f"- {c['neden']}: {c['onceki']} ({c['kaynak']}) · benzerlik {c['benzerlik']}" for c in k["tekrar_kontrolu"]] \
        or ["- Önceki konularla örtüşme bulunmadı."]
    L += ["", "## İlgili açık araştırma soruları (yayımlanmış raporlardan)", ""]
    L += [f"- {q['metin']} (`{q['rapor']}`)" for q in k["acik_sorular"]] or ["- Eşleşen açık soru yok."]
    L += ["", "## Erişilemeyen kaynaklar", ""]
    L += [f"- {e['ad']}: `{e['yol']}` — {e['neden']}" for e in k["erisilemeyen_kaynaklar"]] or ["- Yok."]
    if k.get("supheli"):
        L += ["", "## Şüpheli içerik (veri olarak işlendi, kullanılmadı)", ""]
        L += [f"- `{x['yol']}` ({x['ad']}): {x['kesit'][0]!r}" for x in k["supheli"]]
    if k.get("gecmis"):
        L += ["", "## Geçmiş", ""] + [f"- {g['zaman']} · {g['olay']}: {g.get('onceki', '-')} → {g.get('yeni', '-')}"
                                      for g in k["gecmis"]]
    return "\n".join(L) + "\n"


def _zaman() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _iskelet(tarih: str, tz: str, b: Baglam) -> dict:
    return {"surum": KAYIT_SURUMU, "tarih": tarih, "saat_dilimi": tz, "olusturma": _zaman(),
            "dayanaklar": b.dayanaklar, "erisilemeyen_kaynaklar": b.erisilemeyen, "supheli": b.supheli,
            "gecmis": []}


def baglam_kur(s, tarih: str) -> Baglam:
    b = Baglam(s)
    b.plan_oku()
    b.db_oku()
    b.wiki_oku()
    b.secimler_oku(tarih)
    b.notlar_oku()
    return b


def acik_kosular(s, tarih: str) -> list[dict]:
    """O tarih için new-run ile açılmış koşular (salt okunur)."""
    yol = s.paths.state_db
    if not yol.exists():
        return []
    c = sqlite3.connect(f"{yol.resolve().as_uri()}?mode=ro", uri=True)
    try:
        # LEFT JOIN: konu satırı eksik koşu da görünür (boş başlık -> seçimle çakışır, ikinci koşu açılmaz).
        rows = c.execute("SELECT r.id, t.title, t.slug, r.status, r.error FROM runs r LEFT JOIN topics t "
                         "ON t.id=r.topic_id WHERE r.run_date=? ORDER BY r.id", (tarih,)).fetchall()
    finally:
        c.close()
    # iptal: kullanıcı kararıyla kapatılmış koşu (db.cancel_run; db import edilmeden önek denetlenir)
    return [{"id": rid, "baslik": title or "", "slug": slug,
             "iptal": st == "failed" and isinstance(er, str) and er.startswith("Kullanıcı iptali: ")}
            for rid, title, slug, st, er in rows]


def kosu_acik_mi(s, tarih: str) -> list[str]:
    """O tarih için açılmış koşuların okunur listesi (araştırma başlamış demektir)."""
    return [f"koşu #{k['id']}: {k['baslik']}" for k in acik_kosular(s, tarih)]


def kosu_araligi(s) -> int:
    """Profildeki `[zamanlama].kosu_araligi_gun` (1–7). Yoksa/geçersizse 1: her gün koşu (eski davranış)."""
    v = (getattr(s, "profile", None) or {}).get("zamanlama", {}).get("kosu_araligi_gun", 1)
    return v if isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 7 else 1


def uretim_bekleme_nedeni(s, tarih: str) -> str | None:
    """Profildeki `[zamanlama].uretim_baslangic_gunu` (YYYY-MM-DD): hedef tarihin bir önceki günü (başlatıcının
    çalıştığı gün) bundan önceyse üretim başlamamıştır. Ayar yoksa/geçersizse None (kısıt yok)."""
    v = (getattr(s, "profile", None) or {}).get("zamanlama", {}).get("uretim_baslangic_gunu")
    try:
        bas = datetime.strptime(v, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None
    calisma_gunu = datetime.strptime(tarih, "%Y-%m-%d").date() - timedelta(days=1)
    if calisma_gunu < bas:
        return (f"Üretim {bas.isoformat()} gününden önce başlamaz (kullanıcı kararı); {tarih} koşusu hazırlanmadı. "
                f"İlk koşu {bas.isoformat()} günü PC açılınca {(bas + timedelta(days=1)).isoformat()} tarihli açılır.")
    return None


def ara_gun_nedeni(s, tarih: str) -> str | None:
    """Önceki (aralık-1) günden birinde seçim kaydı veya koşu varsa bu tarih ara gündür; nedeni döner, yoksa None.
    Çapa sabit bir başlangıç tarihi değil son koşudur: kaçırılan günler sonraki koşuyu kaydırır, iş birikmez.
    Salt okunur; kayıt veya DB oluşturmaz."""
    aralik = kosu_araligi(s)
    gun = datetime.strptime(tarih, "%Y-%m-%d").date()
    for i in range(1, aralik):
        onceki = (gun - timedelta(days=i)).isoformat()
        try:
            k = kayit_oku(s, onceki)
        except SecimHatasi:
            k = {}                       # okunamayan kayıt: temkinli davran, ara gün say
        kosular = acik_kosular(s, onceki)
        acik = [f"koşu #{x['id']}: {x['baslik']}" for x in kosular if not x.get("iptal")]
        # İptal: koşuya bağlanmamış seçim iptali veya o tarihteki tüm koşuların kullanıcı iptali -> sayılmaz.
        iptal = isinstance(k, dict) and ((k.get("iptal") and not k.get("kosu"))
                                         or (k.get("kosu") and kosular and not acik))
        if k is not None and not iptal:
            return (f"{tarih} ara gün: koşu aralığı {aralik} gün ve {onceki} için seçim kaydı var. "
                    f"Sonraki koşu en erken {(gun + timedelta(days=aralik - i)).isoformat()}.")
        if acik:
            return (f"{tarih} ara gün: koşu aralığı {aralik} gün ve {onceki} tarihinde koşu var "
                    f"({'; '.join(acik)}). Sonraki koşu en erken {(gun + timedelta(days=aralik - i)).isoformat()}.")
    return None


def kosu_cakismalari(s, tarih: str, kayit: dict) -> tuple[list[dict], list[dict]]:
    """Döner: (açık koşular, seçim kaydıyla çakışanlar). Koşu konusu seçimle yalnız tam başlık büyük/küçük harf
    duyarsız (casefold, baş/son boşluk hariç) eşitse aynı sayılır. Slug kullanılmaz: slugify 60 karakterde keser
    ve aksanları atar, bu yüzden farklı uzun başlıklar aynı slug'ı üretebilir."""
    kosular = acik_kosular(s, tarih)
    b = kayit["secim"]["baslik"].strip().casefold()
    return kosular, [k for k in kosular if k["baslik"].strip().casefold() != b]


def otomatik_sec(s, tarih: str) -> tuple[dict, bool]:
    """Döner: (kayıt, yeni_mi). Kayıt varsa (kullanıcı veya otomatik) dokunulmaz. Kayıt yokken o tarih için
    new-run ile koşu açılmışsa KosuAcik: koşunun konusu belirleyicidir, farklı bir otomatik seçim kaydedilmez."""
    with tarih_kilidi(s, tarih):
        return _otomatik_sec(s, tarih)


def _otomatik_sec(s, tarih: str) -> tuple[dict, bool]:
    mevcut = kayit_oku(s, tarih)
    if mevcut is not None:
        return mevcut, False
    acik = kosu_acik_mi(s, tarih)
    if acik:
        raise KosuAcik(f"{tarih} için koşu zaten açılmış ({'; '.join(acik)}); otomatik seçim kaydedilmedi. "
                       "Araştırma bu koşunun konusuyla sürer.")
    neden = ara_gun_nedeni(s, tarih)
    if neden:
        raise AraGun(neden + " Otomatik seçim kaydedilmedi.")
    b = baglam_kur(s, tarih)
    adaylar = [d for d in degerlendir(b) if not d["tekrar"]]
    if not adaylar:
        raise SecimHatasi("Uygun konu bulunamadı: bekleyen plan konusu yok ya da hepsi önceki konuların tekrarı. "
                          "Kayıt yazılmadı; 'belirle' ile konu verin veya yeni plan dönemi ekleyin.")
    d = en_iyi_aday(s, adaylar)
    k = d["konu"]
    kayit = _iskelet(tarih, s.timezone, b)
    kayit["secim"] = {"kaynak": "otomatik", "konu_id": k.get("id"), "baslik": k.get("baslik", ""),
                      "arastirma_sorusu": k.get("arastirma_sorusu", ""), "alan": k.get("alan", ""),
                      "anahtar_tr": _liste(k.get("anahtar_tr")), "anahtar_en": _liste(k.get("anahtar_en")),
                      "dahil": _liste(k.get("dahil")), "haric": _liste(k.get("haric")),
                      "gerekce": gerekce_yaz(d, b, secim_kurali(s)), "plan_kaynagi": k.get("_kaynak"), "puan": d["puan"]}
    if kuram_temizle(k.get("kuram")):
        kayit["secim"]["kuram"] = kuram_temizle(k.get("kuram"))
    kayit["kullanici_kilidi"] = False
    kayit["tekrar_kontrolu"] = d["cakisma"]
    kayit["acik_sorular"] = d["bosluk"]
    kayit["elenen_tekrarlar"] = [{"konu_id": x["konu"].get("id"), "baslik": x["konu"].get("baslik"),
                                  "cakisma": x["cakisma"][0]} for x in degerlendir(b) if x["tekrar"]]
    kayit["revizyon"] = 1
    kayit["gecmis"].append({"zaman": kayit["olusturma"], "olay": "otomatik_secim", "yeni": k.get("baslik")})
    try:
        _yaz(kayit_yolu(s, tarih), kayit, yeni=True)
    except FileExistsError:            # eşzamanlı başka çalıştırma önce yazdı
        return kayit_oku(s, tarih), False
    return kayit, True


def kullanici_belirle(s, tarih: str, baslik: str | None, soru: str | None, gerekce: str | None,
                      konu_id: str | None = None, kw_tr: str = "", kw_en: str = "") -> dict:
    with tarih_kilidi(s, tarih):      # kontrol + oku + yaz tek kilit altında: geçmiş kaybolmaz, .md bayatlamaz
        return _kullanici_belirle(s, tarih, baslik, soru, gerekce, konu_id, kw_tr, kw_en)


def _kullanici_belirle(s, tarih, baslik, soru, gerekce, konu_id, kw_tr, kw_en) -> dict:
    acik = kosu_acik_mi(s, tarih)
    if acik:
        raise SecimHatasi(f"{tarih} için araştırma başladı ({'; '.join(acik)}). Konu bu kayıtta değiştirilmez; "
                          "set-title yalnız DB başlığını değiştirir ve konu değişikliği sayılmaz. "
                          "Bkz. docs/konu-secimi.md → 'Araştırma başladıktan sonra konu değişikliği'.")
    bagli = kayit_oku(s, tarih)
    if bagli is not None and bagli.get("kosu"):
        raise SecimHatasi(f"{tarih} seçimi koşu #{bagli['kosu'].get('run_id')} ile açıldı ve kilitlendi; konu bu "
                          "kayıtta değiştirilmez (bkz. docs/konu-secimi.md → Tasarım noktası 2).")
    b = baglam_kur(s, tarih)
    plan = None
    if konu_id:
        plan = next((k for k in b.adaylar if k.get("id") == konu_id), None)
        if plan is None:
            raise SecimHatasi(f"Plan konusu bulunamadı veya bekleyen durumda değil: {konu_id}")
    baslik = (baslik or (plan or {}).get("baslik") or "").strip()
    soru = (soru or (plan or {}).get("arastirma_sorusu") or "").strip()
    if not baslik or "\n" in baslik or len(baslik) > 300:
        raise SecimHatasi("Başlık boş olmayan, tek satırlık ve en fazla 300 karakter olmalı.")
    if not soru or len(soru) > 1000:
        raise SecimHatasi("Dar araştırma sorusu zorunlu (en fazla 1000 karakter).")
    konu = dict(plan or {}, baslik=baslik, arastirma_sorusu=soru)
    if kw_tr:
        konu["anahtar_tr"] = _liste(kw_tr)
    if kw_en:
        konu["anahtar_en"] = _liste(kw_en)
    mevcut = kayit_oku(s, tarih)
    kayit = _iskelet(tarih, s.timezone, b)
    if mevcut:
        kayit["olusturma"] = mevcut.get("olusturma", kayit["olusturma"])
        kayit["gecmis"] = list(mevcut.get("gecmis", []))
    kayit["revizyon"] = (mevcut.get("revizyon", 1) if mevcut else 0) + 1
    c = cakisma(konu, b.onceki)
    kayit["secim"] = {"kaynak": "kullanici", "konu_id": konu.get("id"), "baslik": baslik, "arastirma_sorusu": soru,
                      "alan": konu.get("alan", ""), "anahtar_tr": _liste(konu.get("anahtar_tr")),
                      "anahtar_en": _liste(konu.get("anahtar_en")), "dahil": _liste(konu.get("dahil")),
                      "haric": _liste(konu.get("haric")),
                      "gerekce": (gerekce or "").strip() or "Kullanıcı kararı (gerekçe belirtilmedi)."}
    if kuram_temizle(konu.get("kuram")):
        kayit["secim"]["kuram"] = kuram_temizle(konu.get("kuram"))
    kayit["kullanici_kilidi"] = True
    kayit["tekrar_kontrolu"] = c        # kullanıcı önceliklidir: örtüşme yalnız uyarıdır, seçimi engellemez
    kayit["acik_sorular"] = bosluk_eslesmesi(konu, b.acik_sorular)
    kayit["gecmis"].append({"zaman": _zaman(), "olay": "kullanici_secimi" if not mevcut else "kullanici_degisikligi",
                            "onceki": mevcut["secim"]["baslik"] if mevcut else None, "yeni": baslik,
                            "gerekce": kayit["secim"]["gerekce"]})
    _yaz(kayit_yolu(s, tarih), kayit, yeni=False)
    return kayit


def secim_iptal(s, tarih: str, gerekce: str) -> dict:
    """Kullanıcı kararı: koşuya bağlanmamış seçim kaydını iptal eder (silmez). Kayıt durur, `iptal` alanı eklenir,
    kullanıcı kilidi etkinleşir; o tarihte otomatik seçim ve koşu açılmaz, ara gün hesabında sayılmaz.
    Koşuya bağlı kayıt iptal edilmez: koşu `cancel-run` ile kapatılır. `belirle` iptali kaldırıp yeni karar yazar."""
    gerekce = (gerekce or "").strip()
    if len(gerekce) < 5:
        raise SecimHatasi("İptal gerekçesi en az 5 karakter olmalı; hiçbir şey yazılmadı.")
    with tarih_kilidi(s, tarih):
        kayit = kayit_oku(s, tarih)
        if kayit is None:
            raise SecimHatasi(f"{tarih} için seçim kaydı yok; iptal edilecek bir şey yok.")
        if kayit.get("kosu"):
            raise SecimHatasi(f"{tarih} seçimi koşu #{kayit['kosu'].get('run_id')} ile açılmış; seçim iptal "
                              "edilmez. Koşuyu 'python -m ybs_asistan cancel-run <id> --reason ...' ile iptal edin.")
        if kayit.get("iptal"):
            return kayit
        kayit["iptal"] = {"zaman": _zaman(), "gerekce": gerekce}
        kayit["kullanici_kilidi"] = True
        kayit["revizyon"] = kayit.get("revizyon", 1) + 1
        kayit.setdefault("gecmis", []).append({"zaman": _zaman(), "olay": "kullanici_iptali",
                                               "onceki": kayit["secim"].get("baslik"), "yeni": None,
                                               "gerekce": gerekce})
        _yaz(kayit_yolu(s, tarih), kayit, yeni=False)
        return kayit


# ---------------------------------------------------------------- seçimden koşu açma (new-run --secim)
def kosu_ac(s, tarih: str, ac, beklenen: tuple[int, str] | None = None,
            onay: dict | None = None) -> tuple[dict, dict, bool]:
    """Kaydedilmiş seçimden koşu açar ve kaydı o koşuya bağlayıp kilitler. Döner: (kayıt, koşu bağı, yeni_mi).

    `ac(plan) -> (run_id, work_dir)` kosu.toml'u ve DB koşusunu oluşturur (cli.py); bu fonksiyon tarih kilidini
    tutar ve seçim kaydına yalnız kendisi yazar. Sıra: kosu.toml → DB → kayıt bağı. Yarıda kesilirse yeniden
    çalıştırma aynı koşuyu bulur (DB benzersizliği + kosu.toml'daki SHA-256) ve yalnız eksik bağı tamamlar.
    Kayıt zaten bağlıysa hiçbir şey yazılmaz (yeniden deneme / eşzamanlı çağrı ikinci koşu açmaz).

    `beklenen=(revizyon, sha256)`: kullanıcının gördüğü seçimin kimliği (arka plan işçisi onayı). Kilit altında
    yeniden okunan kayıt bununla eşleşmezse `EskiOnay`; kayıt zaten bağlıysa bağın açılış kimliğiyle eşleşmeli.
    `onay`: bağa `isci_onayi` olarak aynı atomik yazımla eklenir (işçinin eleme kapısına kadar devam yetkisi)."""
    with tarih_kilidi(s, tarih):
        p = kayit_yolu(s, tarih)
        try:
            ham = p.read_bytes()
        except FileNotFoundError:
            raise SecimHatasi(f"{tarih} için seçim kaydı yok; koşu açılmadı. Önce konu seçin: "
                              "'python -m ybs_asistan.konu_secimi belirle --tarih ...' (veya 'sec').") from None
        try:
            kayit = json.loads(ham.decode("utf-8"))
            secim = kayit["secim"]
        except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
            raise SecimHatasi(f"{p.name} bozuk; elle incelenmeli, koşu açılmadı ({type(exc).__name__}).") from exc
        if kayit.get("tarih") != tarih:
            raise SecimHatasi(f"{p.name} içindeki tarih ({kayit.get('tarih')!r}) dosya adıyla uyuşmuyor; koşu açılmadı.")
        if beklenen is not None:
            b_rev, b_sha = beklenen
            bag0 = kayit.get("kosu")
            kimlik = ((bag0.get("kayit_revizyon"), bag0.get("kayit_sha256")) if isinstance(bag0, dict)
                      else (kayit.get("revizyon", 1), hashlib.sha256(ham).hexdigest()))
            if kimlik != (b_rev, b_sha):
                raise EskiOnay(f"Onay güncel değil: gösterilen seçim revizyon {b_rev}, ancak kayıt değişmiş "
                               f"(şu an revizyon {kimlik[0]}). Koşu açılmadı; güncel seçimi yeniden onaylayın.")
        if kayit.get("kosu"):
            return kayit, kayit["kosu"], False
        if kayit.get("iptal"):
            raise SecimHatasi(f"{tarih} seçimi kullanıcı tarafından iptal edildi; koşu açılmadı. Yeni konu için "
                              "'belirle' kullanın.")
        baslik = (secim.get("baslik") or "").strip()
        soru = (secim.get("arastirma_sorusu") or "").strip()
        if not baslik or "\n" in baslik or len(baslik) > 300:
            raise SecimHatasi("Seçim kaydında geçerli başlık yok; koşu açılmadı.")
        if not soru:
            raise SecimHatasi("Seçim kaydında araştırma sorusu yok (belirtilmemiş); koşu açılmadı. "
                              "'belirle --soru ...' ile soruyu ekleyin.")
        kosular, cakisan = kosu_cakismalari(s, tarih, kayit)
        baska_slug = [x for x in kosular if x not in cakisan and x["slug"] != slugify(baslik)]
        if baska_slug:
            raise KosuCakismasi(
                f"ÇAKIŞMA: {tarih} seçimi '{baslik}' ile aynı başlıklı koşu başka kısa adla açılmış ("
                + "; ".join(f"koşu #{x['id']}: {x['slug']}" for x in baska_slug)
                + "). Koşu açılmadı, kayıt değişmedi; elle incelenmeli.")
        if cakisan:
            raise KosuCakismasi(
                f"ÇAKIŞMA: {tarih} seçimi '{baslik}', ancak aynı tarihte farklı konulu koşu açık ("
                + "; ".join(f"koşu #{x['id']}: {x['baslik']}" for x in cakisan)
                + "). Koşu açılmadı, kayıt değişmedi; hangisinin geçerli olduğuna kullanıcı karar vermeli.")
        revizyon = kayit.get("revizyon", 1)
        plan = {"tarih": tarih, "baslik": baslik, "slug": slugify(baslik), "arastirma_sorusu": soru,
                "anahtar_tr": _liste(secim.get("anahtar_tr")), "anahtar_en": _liste(secim.get("anahtar_en")),
                "dahil": _liste(secim.get("dahil")), "haric": _liste(secim.get("haric")),
                "secim_kaydi": _goreli(p, s.root), "secim_sha256": hashlib.sha256(ham).hexdigest(),
                "secim_revizyon": revizyon, "konu_id": secim.get("konu_id") or ""}
        if kuram_temizle(secim.get("kuram")):
            plan["kuram"] = kuram_temizle(secim.get("kuram"))
        if onay:
            plan["acilis"] = "isci_onayi"
        run_id, work = ac(plan)
        bag = {"run_id": run_id, "work_dir": _goreli(Path(work), s.root), "kayit_sha256": plan["secim_sha256"],
               "kayit_revizyon": revizyon, "acilis": _zaman()}
        # Yetki yalnız açılışı işçi onayının başlattığı koşuya: yarım kalmış ELLE açılış (new-run --secim)
        # eski ekrandan gelen onayla tamamlanırsa bağ yazılır ama yetki verilmez (ac, kosu.toml'daki acilis'i döner).
        if onay and plan.get("acilis_kaynagi") == "isci_onayi":
            bag["isci_onayi"] = dict(onay, zaman=bag["acilis"])
        yeni = dict(kayit, kosu=bag, revizyon=revizyon + 1)
        yeni["gecmis"] = list(kayit.get("gecmis", [])) + [
            {"zaman": bag["acilis"], "olay": "kosu_acildi", "onceki": baslik, "yeni": f"koşu #{run_id} (kilitli)"}]
        _yaz(p, yeni, yeni=False)
        return yeni, bag, True


# ---------------------------------------------------------------- komut satırı
def _ozet_yaz(k: dict, yeni: bool | None = None) -> None:
    s = k["secim"]
    if yeni is False:
        print(f"{k['tarih']} için seçim zaten var ({'kullanıcı' if s['kaynak'] == 'kullanici' else 'otomatik'}); "
              "yeni seçim yapılmadı.")
    print(f"Tarih     : {k['tarih']} ({k['saat_dilimi']})")
    print(f"Başlık    : {s['baslik']}")
    print(f"Soru      : {s.get('arastirma_sorusu') or 'belirtilmemiş'}")
    print(f"Gerekçe   : {s['gerekce']}")
    print("Dayanaklar: " + ("; ".join(d["yol"] for d in k["dayanaklar"]) or "yok"))
    for c in k.get("tekrar_kontrolu", [])[:3]:
        print(f"Uyarı     : {c['neden']} — {c['onceki']} (benzerlik {c['benzerlik']})")
    for e in k.get("erisilemeyen_kaynaklar", []):
        print(f"Erişilemedi: {e['ad']} — {e['yol']} ({e['neden']})")
    for x in k.get("supheli", []):
        print(f"Şüpheli   : {x['yol']} ({x['ad']}) — kullanılmadı, insana bildirildi")
    if k.get("kosu"):
        print(f"Koşu      : #{k['kosu']['run_id']} ({k['kosu']['work_dir']}); kayıt kilitli")
    print(f"Revizyon  : {k.get('revizyon', 1)}")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="ybs-konu", description="Ertesi günün araştırma konusunu seç ve kaydet")
    sub = p.add_subparsers(dest="cmd", required=True)
    for ad, yardim in (("sec", "otomatik seçim (kayıt varsa dokunmaz)"), ("goster", "kaydı göster"),
                       ("belirle", "kullanıcı kararı: konu ver veya değiştir (öncelikli, kilitli)"),
                       ("iptal", "kullanıcı kararı: koşuya bağlanmamış seçimi iptal et (silmez)")):
        sp = sub.add_parser(ad, help=yardim)
        sp.add_argument("--tarih", help="YYYY-MM-DD (varsayılan: yarın, Europe/Istanbul)")
    bl = sub.choices["belirle"]
    bl.add_argument("--konu-id", help="plan dönemindeki bekleyen konu kimliği (ör. K12-...)")
    bl.add_argument("--baslik")
    bl.add_argument("--soru", help="dar araştırma sorusu")
    bl.add_argument("--gerekce")
    bl.add_argument("--kw-tr", default="")
    bl.add_argument("--kw-en", default="")
    sub.choices["iptal"].add_argument("--gerekce", required=True)
    args = p.parse_args(argv)
    # Çıkış kodları: 0 tamam · 1 hiçbir şey kaydedilmedi/hata · 2 dikkat: koşu çakışması veya karar JSON'a
    # kaydedildi ama .md görünümü yazılamadı.
    s = load_settings()
    kod = 0
    try:
        tarih = args.tarih or hedef_tarih(s.timezone)
        kayit_yolu(s, tarih)          # tarih doğrulaması, her şeyden önce
        if args.cmd == "iptal":
            try:
                k = secim_iptal(s, tarih, args.gerekce)
            except GorunumHatasi as exc:
                print(f"İptal JSON'a KAYDEDİLDİ; Markdown görünümü GÜNCELLENEMEDİ ({exc}).")
                return 2
            print(f"{tarih} seçimi iptal edildi ({k['secim']['baslik']}); kayıt silinmedi, bu tarihte koşu açılmaz.")
            return 0
        if args.cmd == "belirle":
            try:
                k = kullanici_belirle(s, tarih, args.baslik, args.soru, args.gerekce, args.konu_id,
                                      args.kw_tr, args.kw_en)
            except GorunumHatasi as exc:
                k = exc.kayit
                _ozet_yaz(k)
                print(f"Karar JSON'a KAYDEDİLDİ (revizyon {k['revizyon']}); kullanıcı kilidi etkin.")
                print(f"Markdown görünümü GÜNCELLENEMEDİ ({exc}); .md hâlâ önceki revizyonu gösterebilir. "
                      "Hata giderilince 'goster' veya 'sec' görünümü JSON'dan yeniler (karar değişmez).")
                print(f"Kayıt: {_goreli(kayit_yolu(s, tarih), s.root)}")
                return 2
            _ozet_yaz(k)
            print("Kullanıcı seçimi kaydedildi ve kilitlendi; otomatik çalıştırmalar bu tarihi değiştirmez.")
        else:
            if args.cmd == "sec":
                try:
                    _, yeni = otomatik_sec(s, tarih)
                except KosuAcik as exc:
                    print(exc)
                    return 0
                except GorunumHatasi as exc:
                    _ozet_yaz(exc.kayit, True)
                    print(f"Seçim JSON'a KAYDEDİLDİ; Markdown görünümü GÜNCELLENEMEDİ ({exc}).")
                    return 2
            with tarih_kilidi(s, tarih):      # süren bir yazımın arasını okumaz; görünümü JSON'a eşitler
                k = kayit_oku(s, tarih)
                esit = md_esitle(s, tarih, k) if k is not None else False
            if k is None:
                print(f"{tarih} için seçim kaydı yok.")
                return 1
            _ozet_yaz(k, yeni if args.cmd == "sec" else None)
            if esit is True:
                print(f"Markdown görünümü JSON'daki revizyon {k.get('revizyon', 1)} ile eşitlendi (karar değişmedi).")
            elif isinstance(esit, OSError):
                print(f"Uyarı     : Markdown görünümü hâlâ yazılamıyor ({type(esit).__name__}: {esit}); "
                      "JSON kaydı geçerli.")
                kod = 2
            kosular, cakisan = kosu_cakismalari(s, tarih, k)
            for x in kosular:
                print(f"Açık koşu : koşu #{x['id']}: {x['baslik']}")
            if cakisan:
                liste = "; ".join("koşu #%s: %s" % (x["id"], x["baslik"]) for x in cakisan)
                print(f"ÇAKIŞMA   : seçim kaydı '{k['secim']['baslik']}', ancak aynı tarihte farklı konuyla koşu açık "
                      f"({liste}). Seçim kaydı "
                      "değiştirilmedi; hangisinin geçerli olduğuna kullanıcı karar vermeli "
                      "(bkz. docs/konu-secimi.md → Tasarım noktası 2).")
                kod = 2
    except SecimHatasi as exc:
        print(exc)
        return 1
    print(f"Kayıt: {_goreli(kayit_yolu(s, tarih), s.root)}")
    return kod


if __name__ == "__main__":
    raise SystemExit(main())
