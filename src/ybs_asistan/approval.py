"""Yapılandırılmış kaynak onay kaydı: work/<run>/onay.json (sözleşme: docs/onay-json.md).

onay.md insan onayı kapısıdır ve değişmez; onay.json yalnız hangi kaynağın hangi kullanım durumuyla
seçildiğini makinece okunur biçimde kaydeder. onay.md serbest metninden karar ÇIKARILMAZ.
Ağ çağrısı yapmaz, DB'ye/dosyaya yazmaz, CLI'ya bağlı değildir.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .synthesis import EXCLUDED, ID_RX, INCLUDED

FILE = "onay.json"
VERSION = 1
STATES = INCLUDED | EXCLUDED
_TOP_KEYS = {"surum", "kararlar"}
_ENTRY_KEYS = {"aday_no", "durum"}


class ApprovalError(ValueError):
    """Eksik, bozuk veya tutarsız onay kaydı."""


@dataclass(frozen=True)
class Approval:
    decisions: dict[str, str]          # aday_no -> durum (listede olan her karar)

    @property
    def approved(self) -> dict[str, str]:
        """Yalnız dahil durumlu kaynaklar. Listede olmayan kaynak onaylı DEĞİLDİR."""
        return {k: v for k, v in self.decisions.items() if v in INCLUDED}

    @property
    def excluded(self) -> tuple[str, ...]:
        return tuple(k for k, v in self.decisions.items() if v in EXCLUDED)

    def is_approved(self, sid: str) -> bool:
        return self.decisions.get(sid) in INCLUDED


def _read_json(path: Path, label: str):
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        raise ApprovalError(f"{label} yok: {path.name}") from None
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ApprovalError(f"{label} okunamadı: {exc.__class__.__name__}") from None


def candidate_ids(run_dir: Path) -> set[str]:
    data = _read_json(Path(run_dir) / "adaylar.json", "adaylar.json")
    if not isinstance(data, list) or not data:
        raise ApprovalError("adaylar.json boş olmayan bir liste değil.")
    ids = {c.get("aday_no") for c in data if isinstance(c, dict)}
    ids.discard(None)
    if not ids:
        raise ApprovalError("adaylar.json içinde 'aday_no' alanı olan aday yok.")
    return ids


def validate(data, known_ids: set[str]) -> Approval:
    """Ayrıştırılmış onay.json içeriğini doğrular. Her ihlal ApprovalError; kısmi kabul yoktur."""
    if not isinstance(data, dict):
        raise ApprovalError("onay.json kökü nesne olmalı.")
    extra = set(data) - _TOP_KEYS
    if extra:
        raise ApprovalError(f"onay.json bilinmeyen alan(lar): {', '.join(sorted(extra))}")
    if data.get("surum") != VERSION or isinstance(data.get("surum"), bool):
        raise ApprovalError(f"Desteklenmeyen onay.json sürümü: {data.get('surum')!r} (beklenen {VERSION}).")
    entries = data.get("kararlar")
    if not isinstance(entries, list) or not entries:
        raise ApprovalError("onay.json içinde boş olmayan 'kararlar' listesi yok.")
    decisions: dict[str, str] = {}
    for i, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            raise ApprovalError(f"karar {i}: nesne olmalı.")
        if set(e) != _ENTRY_KEYS:
            raise ApprovalError(f"karar {i}: alanlar tam olarak 'aday_no' ve 'durum' olmalı; bulunan: {sorted(e)}")
        sid, durum = e["aday_no"], e["durum"]
        if not isinstance(sid, str) or not ID_RX.fullmatch(sid):
            raise ApprovalError(f"karar {i}: geçersiz kaynak kimliği {sid!r}.")
        if sid in decisions:
            raise ApprovalError(f"Yinelenen kaynak kimliği: {sid}")
        if sid not in known_ids:
            raise ApprovalError(f"{sid}: adaylar.json içinde yok.")
        if durum not in STATES:
            raise ApprovalError(f"{sid}: bilinmeyen durum {durum!r}; izinli: {', '.join(sorted(STATES))}")
        decisions[sid] = durum
    if not any(d in INCLUDED for d in decisions.values()):
        raise ApprovalError("onay.json içinde dahil durumlu (onaylı) kaynak yok.")
    return Approval(decisions)


def load_approval(run_dir: Path) -> Approval:
    """work/<run>/onay.json'u adaylar.json'a karşı doğrular. onay.md okunmaz/yorumlanmaz."""
    run = Path(run_dir)
    return validate(_read_json(run / FILE, FILE), candidate_ids(run))
