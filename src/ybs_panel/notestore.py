"""Panelin kişisel makale notları (yalnız standart kütüphane).

Dosyalar: panel_notlari/kosu-<koşu kimliği>/<aday no>.json (bir makale = bir dosya). Panelin yazabildiği tek araştırma-dışı
alandır: araştırma SQLite kaydına, raw/, reports/, wiki/ veya work/ klasörlerine yazılmaz.

Kurallar:
- Not, koşu kimliği (tamsayı) ve sabit aday kimliğiyle (A01...) ilişkilenir; yol yalnız bu iki değerden türetilir.
- Yazma atomiktir (aynı klasörde geçici dosya + fsync + os.replace) ve `revizyon` ile eşzamanlı değişiklik reddedilir.
- Silme yoktur; boş not da bir sürüm olarak kaydedilir.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .planstore import atomic_write_json

MAX_NOTE = 20000
MAX_CARD_STORE = 1_000_000          # KARTLAR kaydı (puan sözlüğü) için ayrı, geniş sınır
GRADES = ("tekrar", "zor", "bildim")
EASE_START, EASE_MIN, EASE_MAX = 2.5, 1.3, 3.0
FIRST_INTERVAL = {"tekrar": 0, "zor": 3, "bildim": 7}
_ADAY = re.compile(r"^A\d{1,4}$")
_KEY = re.compile(r"^(?:A\d{1,4}|OZET|DURUM|KARTLAR)$")
_LOCK = threading.Lock()


class NoteError(ValueError):
    """Kullanıcıya gösterilebilir not hatası."""


def schedule(prev: dict | None, grade: str) -> dict:
    """Basit SM-2: önceki kart kaydı ve puandan yeni aralık (gün), kolaylık ve başarılı tekrar sayısı.

    - tekrar: kart bugün yeniden sorulur (aralık 0), kolaylık düşer, seri sıfırlanır.
    - zor: ilk kez 3 gün; sonra aralık × 1,2 (en az +1 gün), kolaylık biraz düşer.
    - bildim: ilk kez 7 gün; sonra aralık × kolaylık, kolaylık biraz artar.
    """
    if grade not in GRADES:
        raise NoteError("Geçersiz kart değerlendirmesi.")
    prev = prev if isinstance(prev, dict) else {}
    try:
        ease = float(prev.get("kolaylik", EASE_START))
    except (TypeError, ValueError):
        ease = EASE_START
    try:
        last = max(0, int(prev.get("aralik", 0)))
    except (TypeError, ValueError):
        last = 0
    if "aralik" not in prev:                      # eski kayıt (aralık alanı yok): tarih ve sonraki farkından türet
        try:
            last = max(0, (date.fromisoformat(prev["sonraki"]) - date.fromisoformat(prev["tarih"])).days)
        except (KeyError, TypeError, ValueError):
            last = 0
    try:
        reps = max(0, int(prev.get("seri", 0)))
    except (TypeError, ValueError):
        reps = 0
    if grade == "tekrar":
        ease, interval, reps = ease - 0.2, 0, 0
    elif grade == "zor":
        ease -= 0.15
        interval = FIRST_INTERVAL["zor"] if last <= 0 else max(last + 1, round(last * 1.2))
        reps += 1
    else:
        ease += 0.1
        interval = FIRST_INTERVAL["bildim"] if last <= 0 else max(last + 1, round(last * ease))
        reps += 1
    ease = round(min(EASE_MAX, max(EASE_MIN, ease)), 2)
    return {"aralik": min(interval, 365), "kolaylik": ease, "seri": reps}


def is_due(rec: dict | None, today_iso: str) -> bool:
    """Kart bugün sorulmalı mı: yalnız `sonraki` tarihi bugün veya öncesiyse."""
    if not isinstance(rec, dict):
        return False
    nxt = rec.get("sonraki") or ""
    return bool(today_iso and nxt and nxt <= today_iso)


class NoteStore:
    def __init__(self, root: Path):
        self.root = root

    def path(self, run_id: int, aday: str) -> Path:
        if not isinstance(run_id, int) or run_id < 1 or not _KEY.match(aday or ""):
            raise NoteError("Geçersiz koşu veya aday kimliği.")
        p = (self.root / f"kosu-{run_id}" / f"{aday}.json").resolve()
        if not p.is_relative_to(self.root.resolve()):
            raise NoteError("Not yolu not klasörünün dışında.")
        return p

    def get(self, run_id: int, aday: str) -> dict | None:
        p = self.path(run_id, aday)
        if not p.is_file():
            return None
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise NoteError(f"Not dosyası okunamadı: {exc}") from exc
        return data if isinstance(data, dict) else None

    def has(self, run_id: int) -> set[str]:
        d = self.root / f"kosu-{run_id}"
        return {p.stem for p in d.glob("A*.json") if _ADAY.match(p.stem)} if d.is_dir() else set()

    def run_progress(self, run_id: int) -> dict:
        """Koşunun kişisel öğrenme durumu (DURUM, OZET dolu mu, makale not sayısı)."""
        status = ""
        has_ozet = False
        try:
            d = self.get(run_id, "DURUM")
            if d and d.get("metin") in ("okudum", "tekrar"):
                status = d["metin"]
        except NoteError:
            pass
        try:
            o = self.get(run_id, "OZET")
            has_ozet = bool(o and (o.get("metin") or "").strip())
        except NoteError:
            pass
        return {"durum": status, "ozet": has_ozet, "not_sayisi": len(self.has(run_id))}

    def card_ratings(self, run_id: int) -> tuple[dict[str, dict], int]:
        """Koşudaki bilgi kartı öz-değerlendirmelerini (bildim/zor/tekrar) ve revizyonu döner."""
        try:
            rec = self.get(run_id, "KARTLAR")
        except NoteError:
            return {}, 0
        if not rec:
            return {}, 0
        rev = int(rec.get("revizyon", 0))
        try:
            data = json.loads(rec.get("metin") or "{}")
        except ValueError:
            return {}, rev
        return (data if isinstance(data, dict) else {}), rev

    def rate_card(self, run_id: int, card_key: str, grade: str, today_iso: str, next_iso: str | None = None) -> dict:
        """Tek bir bilgi kartının öz-değerlendirmesini atomik olarak kaydeder.

        Sonraki tekrar tarihi `schedule` ile önceki kayıttan hesaplanır; `next_iso` yalnız geriye uyumluluk için
        kabul edilir ve yok sayılır."""
        if grade not in GRADES:
            raise NoteError("Geçersiz kart değerlendirmesi.")
        ck = (card_key or "").strip()[:32]
        if not ck:
            raise NoteError("Geçersiz kart kimliği.")
        try:
            today = date.fromisoformat(today_iso)
        except (TypeError, ValueError) as exc:
            raise NoteError("Geçersiz tarih.") from exc
        with _LOCK:
            ratings, rev = self.card_ratings(run_id)
            old = ratings.get(ck)
            if isinstance(old, dict) and old.get("durum") == grade and old.get("tarih") == today_iso and grade != "tekrar":
                return self.get(run_id, "KARTLAR") or {}   # aynı gün aynı puan (yinelenen gönderim): vade ilerlemez
            sch = schedule(old, grade)
            ratings[ck] = {"durum": grade, "tarih": today_iso,
                           "sonraki": (today + timedelta(days=sch["aralik"])).isoformat(), **sch}
            return self._save_locked(
                run_id, "KARTLAR", json.dumps(ratings, ensure_ascii=False, separators=(",", ":")), rev,
                "Kart değerlendirmeleri", max_len=MAX_CARD_STORE,
            )

    def due_cards_count(self, run_id: int, today_iso: str) -> dict:
        """Koşu için pekiştirilen ve bugün tekrar bekleyen kart sayılarını döner."""
        ratings, _ = self.card_ratings(run_id)
        mastered = 0
        due = 0
        for v in ratings.values():
            if not isinstance(v, dict):
                continue
            if is_due(v, today_iso):
                due += 1
            elif v.get("durum") == "bildim":
                mastered += 1
        return {"toplam_puanli": len(ratings), "bildim": mastered, "tekrar_bekleyen": due}

    def all_for_run(self, run_id: int) -> dict:
        """Çalışma Defterim için koşunun tüm kişisel notlarını (DURUM, OZET ve A*.json) okur."""
        d = self.root / f"kosu-{run_id}"
        if not d.is_dir():
            return {"durum": "", "ozet": None, "makaleler": []}
        durum_val = ""
        ozet_rec = None
        articles: list[dict] = []
        for p in sorted(d.glob("*.json")):
            stem = p.stem
            if not _KEY.match(stem):
                continue
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            if stem == "DURUM":
                if data.get("metin") in ("okudum", "tekrar"):
                    durum_val = data["metin"]
            elif stem == "OZET":
                if (data.get("metin") or "").strip():
                    ozet_rec = data
            elif _ADAY.match(stem) and (data.get("metin") or "").strip():
                articles.append(data)
        return {"durum": durum_val, "ozet": ozet_rec, "makaleler": articles}

    def _save_locked(self, run_id: int, aday: str, text: str, rev: int, title: str = "",
                     max_len: int = MAX_NOTE) -> dict:
        text = (text or "").replace("\r\n", "\n")
        if len(text) > max_len:
            raise NoteError(f"Not en fazla {max_len} karakter olabilir ({len(text)} karakter gönderildi).")
        cur = self.get(run_id, aday)
        cur_rev = int((cur or {}).get("revizyon", 0))
        if rev != cur_rev:
            raise NoteError("Not başka bir sekmede değişti. Sayfayı yenileyip metninizi yeniden ekleyin.")
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        data = {"kosu_id": run_id, "aday_no": aday, "makale": title[:400], "metin": text,
                "olusturma": (cur or {}).get("olusturma", now), "guncelleme": now, "revizyon": cur_rev + 1}
        atomic_write_json(self.path(run_id, aday), data)
        return data

    def save(self, run_id: int, aday: str, text: str, rev: int, title: str = "") -> dict:
        with _LOCK:
            return self._save_locked(run_id, aday, text, rev, title)
