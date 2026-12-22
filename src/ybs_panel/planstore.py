"""Konu dönemleri için kalıcı veri katmanı (yalnız standart kütüphane).

Dosyalar: plans/donemler/<DNN>.json (bir dönem = bir dosya). İlk dönem plans/plan_15gun.toml'dan bir kez kopyalanır;
kaynak TOML hiçbir zaman değiştirilmez.

Kurallar:
- Konu kimliği (`id`) sıra numarasından ve takvim tarihinden bağımsızdır; bir kez verilir, değişmez.
- Gün sırası listedeki konumdan türetilir (`sira` saklanmaz). Tarih yalnız dönem başlangıç tarihi varsa hesaplanır.
- Yalnız başlamamış (`durum == "bekliyor"`) konu düzenlenebilir ve sıralanabilir; düzenlemede eski değerler `gecmis`e eklenir.
- Kaydetme araştırma başlatmaz; silme işlemi yoktur.
- Yazma atomiktir (aynı klasörde geçici dosya + fsync + os.replace) ve `revizyon` ile eşzamanlı değişiklik reddedilir.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import tempfile
import threading
import tomllib
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

TOPIC_FIELDS = ("baslik", "arastirma_sorusu", "alan", "anahtar_tr", "anahtar_en", "dahil", "haric", "ybs_katkisi")
STATES = ("bekliyor", "basladi", "tamamlandi", "iptal")
PERIOD_STATES = ("taslak", "onaylandi", "tamamlandi")
NEW_PERIOD_THRESHOLD = 3
_ID_RX = re.compile(r"^D\d{2,3}$")
_LOCK = threading.Lock()


class StoreError(ValueError):
    """Kullanıcıya gösterilebilir doğrulama veya çakışma hatası."""

    def __init__(self, message: str, fields: dict[str, str] | None = None):
        super().__init__(message)
        self.fields = fields or {}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.translate(str.maketrans("ıİ", "iI"))).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "konu"


def atomic_write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


# ------------------------------------------------------------------ doğrulama
def _clean(s: str) -> str:
    s = "".join(ch for ch in str(s) if ch in "\n\t" or unicodedata.category(ch)[0] != "C")
    return re.sub(r"[ \t]+", " ", s).strip()


def _items(raw: str | list, *, sep: str) -> list[str]:
    if isinstance(raw, list):
        parts = raw
    else:
        parts = re.split(sep, raw or "")
    return [p for p in (_clean(x) for x in parts) if p]


def validate_topic(form: dict, areas: list[str], current_area: str | None = None) -> dict:
    """Form girdisini doğrular; hata varsa alan bazlı mesajlarla StoreError fırlatır."""
    errs: dict[str, str] = {}
    t = {
        "baslik": _clean(form.get("baslik", "")),
        "arastirma_sorusu": _clean(form.get("arastirma_sorusu", "")),
        "alan": _clean(form.get("alan", "")),
        "anahtar_tr": _items(form.get("anahtar_tr", ""), sep=r"[\n,;]"),
        "anahtar_en": _items(form.get("anahtar_en", ""), sep=r"[\n,;]"),
        "dahil": _items(form.get("dahil", ""), sep=r"\n"),
        "haric": _items(form.get("haric", ""), sep=r"\n"),
        "ybs_katkisi": _clean(form.get("ybs_katkisi", "")),
    }
    if not 5 <= len(t["baslik"]) <= 200:
        errs["baslik"] = "Başlık 5–200 karakter olmalı."
    q = t["arastirma_sorusu"]
    if not 15 <= len(q) <= 600:
        errs["arastirma_sorusu"] = "Araştırma sorusu 15–600 karakter olmalı."
    elif q.count("?") != 1 or not q.endswith("?"):
        errs["arastirma_sorusu"] = "Tek bir soru yazın; soru işaretiyle bitmeli ve yalnız bir soru işareti içermeli."
    allowed = set(areas) | ({current_area} if current_area else set())
    if t["alan"] not in allowed:
        errs["alan"] = "Araştırma profilindeki alanlardan birini seçin."
    for f, label in (("anahtar_tr", "Türkçe"), ("anahtar_en", "İngilizce")):
        if not 1 <= len(t[f]) <= 12:
            errs[f] = f"{label} anahtar kelime: 1–12 öğe (virgül veya satır sonuyla ayırın)."
        elif any(len(x) > 80 for x in t[f]):
            errs[f] = f"{label} anahtar kelimelerin her biri en fazla 80 karakter olmalı."
    for f, label in (("dahil", "Dahil etme"), ("haric", "Dışlama")):
        if not 1 <= len(t[f]) <= 10:
            errs[f] = f"{label} ölçütü: 1–10 satır (her ölçüt ayrı satıra)."
        elif any(len(x) > 300 for x in t[f]):
            errs[f] = f"{label} ölçütlerinin her biri en fazla 300 karakter olmalı."
    if len(t["ybs_katkisi"]) > 600:
        errs["ybs_katkisi"] = "YBS açısından katkı en fazla 600 karakter olmalı."
    # İsteğe bağlı dayanak kuram (D02'den itibaren). Formda yoksa hiç eklenmez: düzenlemede mevcut kuram korunur.
    if form.get("kuram") is not None:
        k = form["kuram"]
        if isinstance(k, str):
            k = {"ad": k}
        if not isinstance(k, dict):
            errs["kuram"] = "Kuram alanı geçersiz."
        else:
            kuram = {"ad": _clean(k.get("ad", "")),
                     "temel_kaynaklar": _items(k.get("temel_kaynaklar", ""), sep=r"\n"),
                     "temel_onerme": _clean(k.get("temel_onerme", "")),
                     "sentezde_kullanim": _clean(k.get("sentezde_kullanim", "")),
                     "arama_en": _items(k.get("arama_en", ""), sep=r"[\n;]")}
            if not 3 <= len(kuram["ad"]) <= 200:
                errs["kuram"] = "Kuram adı 3–200 karakter olmalı."
            elif len(kuram["temel_kaynaklar"]) > 6 or any(len(x) > 400 for x in kuram["temel_kaynaklar"]):
                errs["kuram"] = "Temel kaynak: en çok 6 satır, her biri en fazla 400 karakter."
            elif len(kuram["arama_en"]) > 6 or any(len(x) > 80 for x in kuram["arama_en"]):
                errs["kuram"] = "Kuram arama ifadesi: en çok 6, her biri en fazla 80 karakter."
            elif len(kuram["temel_onerme"]) > 600 or len(kuram["sentezde_kullanim"]) > 600:
                errs["kuram"] = "Kuram açıklamaları en fazla 600 karakter olmalı."
            else:
                t["kuram"] = {a: v for a, v in kuram.items() if v}
    if errs:
        raise StoreError("Form kaydedilmedi; işaretli alanları düzeltin.", errs)
    return t


# ------------------------------------------------------------------ depo
class PlanStore:
    def __init__(self, plans_dir: Path):
        self.plans = plans_dir
        self.dir = plans_dir / "donemler"

    # --- okuma
    def _path(self, pid: str) -> Path:
        if not _ID_RX.match(pid or ""):
            raise StoreError("Geçersiz dönem kimliği.")
        p = (self.dir / f"{pid}.json").resolve()
        if p.parent != self.dir.resolve():
            raise StoreError("Geçersiz dönem yolu.")
        return p

    def periods(self) -> list[dict]:
        if not self.dir.exists():
            return []
        out = []
        for f in sorted(self.dir.glob("D*.json")):
            if _ID_RX.match(f.stem):
                out.append(json.loads(f.read_text(encoding="utf-8")))
        return out

    def get(self, pid: str) -> dict:
        p = self._path(pid)
        if not p.exists():
            raise StoreError("Dönem bulunamadı.")
        return json.loads(p.read_text(encoding="utf-8"))

    def current(self) -> dict | None:
        """Tamamlanmamış ilk dönem."""
        return next((d for d in self.periods() if d["durum"] != "tamamlandi"), None)

    @staticmethod
    def remaining(period: dict) -> int:
        return sum(1 for k in period["konular"] if k.get("durum") != "tamamlandi")

    def next_period_status(self) -> dict:
        """Sonraki dönem gereksinimi: mevcut dönemde ≤3 konu kalınca ve sonrasında onaylı dönem yoksa gerekli."""
        ps = self.periods()
        cur = self.current()
        if cur is None:
            return {"durum": "donem_yok", "gerekli": True, "kalan": 0, "sonraki": None}
        later = [d for d in ps if d["id"] > cur["id"]]
        approved = next((d for d in later if d["durum"] == "onaylandi"), None)
        draft = next((d for d in later if d["durum"] == "taslak"), None)
        kalan = self.remaining(cur)
        return {"durum": "onayli" if approved else ("taslak" if draft else "yok"),
                "gerekli": kalan <= NEW_PERIOD_THRESHOLD and approved is None,
                "kalan": kalan, "sonraki": approved or draft, "mevcut": cur}

    # --- yazma (tek kilit altında, revizyon denetimli, atomik)
    def _save(self, period: dict, expected_rev: int | None) -> dict:
        p = self._path(period["id"])
        if p.exists():
            on_disk = json.loads(p.read_text(encoding="utf-8"))
            if expected_rev is not None and on_disk.get("revizyon") != expected_rev:
                raise StoreError("Dönem bu sayfa açıldıktan sonra değişti. Sayfayı yenileyip yeniden deneyin.")
        period["revizyon"] = int(period.get("revizyon", 0)) + 1
        period["guncelleme"] = now()
        atomic_write_json(p, period)
        return period

    def ensure_initial(self) -> dict | None:
        """İlk dönemi plan_15gun.toml'dan bir kez oluşturur (içerik ve kimlikler birebir). Varsa dokunmaz."""
        with _LOCK:
            if self.periods():
                return None
            src = self.plans / "plan_15gun.toml"
            if not src.exists():
                return None
            plan = tomllib.loads(src.read_text(encoding="utf-8"))
            konular = []
            for k in sorted(plan.get("konu", []), key=lambda x: x["sira"]):
                item = {f: k.get(f) for f in ("id", "onceki_id", *TOPIC_FIELDS, "literatur_durumu") if f in k}
                item.update(durum="bekliyor", eklenme=now(), kaynak="plan_15gun.toml", gecmis=[])
                konular.append(item)
            period = {"id": "D01", "ad": "Dönem 1", "durum": "taslak", "revizyon": 0, "olusturma": now(),
                      "kaynak": f"plans/plan_15gun.toml (sürüm {plan.get('plan', {}).get('surum')})",
                      "baslangic_tarihi": plan.get("plan", {}).get("baslangic_tarihi") or None, "onay": None,
                      "ortak_olcutler": plan.get("ortak_olcutler", {}), "konular": konular}
            return self._save(period, None)

    def create_period(self, ad: str) -> dict:
        with _LOCK:
            ps = self.periods()
            if any(d["durum"] == "taslak" and d["id"] > (self.current() or {"id": ""})["id"] for d in ps):
                raise StoreError("Zaten taslak bir sonraki dönem var; önce onu tamamlayın veya onaylayın.")
            ad = _clean(ad)
            if not 3 <= len(ad) <= 60:
                raise StoreError("Dönem adı 3–60 karakter olmalı.", {"ad": "Dönem adı 3–60 karakter olmalı."})
            n = max((int(d["id"][1:]) for d in ps), default=0) + 1
            period = {"id": f"D{n:02d}", "ad": ad, "durum": "taslak", "revizyon": 0, "olusturma": now(),
                      "kaynak": "panel (elle oluşturuldu)", "baslangic_tarihi": None, "onay": None,
                      "ortak_olcutler": (ps[-1].get("ortak_olcutler", {}) if ps else {}), "konular": []}
            return self._save(period, None)

    def add_topic(self, pid: str, form: dict, areas: list[str], rev: int) -> dict:
        with _LOCK:
            period = self.get(pid)
            if period["durum"] == "tamamlandi":
                raise StoreError("Tamamlanmış döneme konu eklenemez.")
            data = validate_topic(form, areas)
            ids = {k["id"] for d in self.periods() for k in d["konular"]}
            tid = f"{slug(data['baslik'])}-{secrets.token_hex(3)}"
            while tid in ids:
                tid = f"{slug(data['baslik'])}-{secrets.token_hex(3)}"
            period["konular"].append({"id": tid, **data, "literatur_durumu": "ön tarama bekliyor", "durum": "bekliyor",
                                      "eklenme": now(), "kaynak": "panel", "gecmis": []})
            self._save(period, rev)
            return period["konular"][-1]

    def update_topic(self, pid: str, tid: str, form: dict, areas: list[str], rev: int) -> dict:
        with _LOCK:
            period = self.get(pid)
            k = next((x for x in period["konular"] if x["id"] == tid), None)
            if k is None:
                raise StoreError("Konu bulunamadı.")
            if k.get("durum") != "bekliyor":
                raise StoreError("Yalnız başlamamış konular düzenlenebilir.")
            data = validate_topic(form, areas, current_area=k.get("alan"))
            changed = {f: k.get(f) for f in TOPIC_FIELDS if k.get(f) != data[f]}
            if "kuram" in data and k.get("kuram") != data["kuram"]:
                changed["kuram"] = k.get("kuram")
            if not changed:
                raise StoreError("Değişiklik yok; kayıt yapılmadı.")
            k.setdefault("gecmis", []).append({"zaman": now(), "onceki": changed})
            k.update(data)
            self._save(period, rev)
            return k

    def move_topic(self, pid: str, tid: str, direction: str, rev: int) -> dict:
        """Başlamamış bir konuyu komşu başlamamış konuyla yer değiştirir. Kimlikler değişmez."""
        with _LOCK:
            period = self.get(pid)
            ks = period["konular"]
            i = next((n for n, x in enumerate(ks) if x["id"] == tid), None)
            if i is None:
                raise StoreError("Konu bulunamadı.")
            j = i - 1 if direction == "yukari" else i + 1 if direction == "asagi" else None
            if j is None:
                raise StoreError("Geçersiz yön.")
            if not 0 <= j < len(ks):
                raise StoreError("Konu zaten en uçta.")
            if ks[i].get("durum") != "bekliyor" or ks[j].get("durum") != "bekliyor":
                raise StoreError("Yalnız başlamamış konular kendi aralarında sıralanabilir.")
            ks[i], ks[j] = ks[j], ks[i]
            self._save(period, rev)
            return period

    def close_period(self, pid: str, rev: int, topic_states: dict[str, str], note: str) -> dict:
        """Kullanıcı kararıyla dönemi kapatır: verilen konuların durumunu (tamamlandi/iptal) yazar, eski durumu
        konunun `gecmis`ine ekler ve dönemi `tamamlandi` yapar. Konu silinmez; listede olmayan konuya dokunulmaz."""
        note = _clean(note)
        if len(note) < 5:
            raise StoreError("Kapanış gerekçesi en az 5 karakter olmalı.")
        with _LOCK:
            period = self.get(pid)
            if period["durum"] == "tamamlandi":
                raise StoreError("Dönem zaten tamamlanmış.")
            by_id = {k["id"]: k for k in period["konular"]}
            bad = [tid for tid, st in topic_states.items() if tid not in by_id or st not in ("tamamlandi", "iptal")]
            if bad:
                raise StoreError(f"Geçersiz konu/durum: {', '.join(bad)}")
            for tid, st in topic_states.items():
                k = by_id[tid]
                if k.get("durum") != st:
                    k.setdefault("gecmis", []).append({"zaman": now(), "onceki": {"durum": k.get("durum")},
                                                       "not": note})
                    k["durum"] = st
            period["durum"] = "tamamlandi"
            period["kapanis"] = {"zaman": now(), "not": note}
            return self._save(period, rev)

    def approve(self, pid: str, rev: int, confirmed: bool) -> dict:
        with _LOCK:
            period = self.get(pid)
            if period["durum"] != "taslak":
                raise StoreError("Yalnız taslak dönem onaylanabilir.")
            if not period["konular"]:
                raise StoreError("Konusu olmayan dönem onaylanamaz.")
            if not confirmed:
                raise StoreError("Onay için kutuyu işaretleyin.", {"onay": "Onay için kutuyu işaretleyin."})
            period["durum"] = "onaylandi"
            period["onay"] = {"zaman": now(), "not": "Panelden kullanıcı onayı. Günlük motor ve zamanlama bağlı "
                                                     "olmadığı için araştırma başlatılmadı."}
            return self._save(period, rev)
