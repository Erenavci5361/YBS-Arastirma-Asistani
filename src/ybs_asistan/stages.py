"""Koşu aşamaları. Sıra sabittir; kesintiden sonra ilk tamamlanmamış aşamadan devam edilir."""
from __future__ import annotations

from enum import StrEnum


class Stage(StrEnum):
    PLANNED = "planned"            # konu ve sorgular belirlendi (kosu.toml)
    SEARCHED = "searched"          # aday künyeler toplandı (adaylar.json)
    SCREENED = "screened"          # Dahil / Hariç / İnsana Sor (eleme.md)
    APPROVED = "approved"          # insan onayı kapısı
    FETCHED = "fetched"            # erişilebilen tam metin/özet raw/ altına alındı
    EXTRACTED = "extracted"        # metin çıkarıldı, üst başlık + şüpheli kontrolü
    SYNTHESIZED = "synthesized"    # sentez.md
    AUDITED = "audited"            # denetim.md (ayrı bağlam)
    PUBLISHED = "published"        # reports/YYYY-MM-DD/<slug>/
    WIKI_INGESTED = "wiki_ingested"


ORDER: list[Stage] = list(Stage)

# İnsan müdahalesi gerektiren aşamalar: motor bunları kendiliğinden geçmez.
HUMAN_GATES: set[Stage] = {Stage.APPROVED}


class RunStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    WAITING_HUMAN = "waiting_human"
    DONE = "done"
    FAILED = "failed"


def next_stage(current: Stage | None) -> Stage | None:
    if current is None:
        return ORDER[0]
    idx = ORDER.index(current)
    return ORDER[idx + 1] if idx + 1 < len(ORDER) else None
