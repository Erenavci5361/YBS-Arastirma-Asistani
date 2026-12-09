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
from datetime import datetime, timezone
from pathlib import Path

from .planstore import atomic_write_json

MAX_NOTE = 20000
_ADAY = re.compile(r"^A\d{1,4}$")
_LOCK = threading.Lock()


class NoteError(ValueError):
    """Kullanıcıya gösterilebilir not hatası."""


class NoteStore:
    def __init__(self, root: Path):
        self.root = root

    def path(self, run_id: int, aday: str) -> Path:
        if not isinstance(run_id, int) or run_id < 1 or not _ADAY.match(aday or ""):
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

    def save(self, run_id: int, aday: str, text: str, rev: int, title: str = "") -> dict:
        text = (text or "").replace("\r\n", "\n")
        if len(text) > MAX_NOTE:
            raise NoteError(f"Not en fazla {MAX_NOTE} karakter olabilir ({len(text)} karakter gönderildi).")
        with _LOCK:
            cur = self.get(run_id, aday)
            cur_rev = int((cur or {}).get("revizyon", 0))
            if rev != cur_rev:
                raise NoteError("Not başka bir sekmede değişti. Sayfayı yenileyip metninizi yeniden ekleyin.")
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            data = {"kosu_id": run_id, "aday_no": aday, "makale": title[:400], "metin": text,
                    "olusturma": (cur or {}).get("olusturma", now), "guncelleme": now, "revizyon": cur_rev + 1}
            atomic_write_json(self.path(run_id, aday), data)
            return data
