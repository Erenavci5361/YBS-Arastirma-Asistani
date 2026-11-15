from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class ProviderError(RuntimeError):
    pass


class Role(StrEnum):
    SCREENER = "screener"
    SYNTHESIZER = "synthesizer"
    AUDITOR = "auditor"


@dataclass
class Task:
    role: Role
    name: str                 # ör. "sentez", "denetim"
    system: str               # sabit kurallar (sözleşme özeti)
    user: str                 # göreve özgü içerik; kaynak metinleri VERİ bloklarında
    output_path: Path         # beklenen çıktı dosyası


@dataclass
class Result:
    status: str               # "completed" | "pending_manual"
    output_path: Path
    note: str = ""


class LLMProvider(ABC):
    name: str = "base"

    def __init__(self, llm_cfg: dict):
        self.cfg = llm_cfg

    def model_for(self, role: Role) -> str:
        return self.cfg.get("roles", {}).get(str(role), {}).get("model", "")

    @abstractmethod
    def run(self, task: Task, packet_dir: Path) -> Result:
        """Görevi çalıştırır. Denetçi görevleri her zaman yeni, boş bağlamla çağrılmalıdır."""
