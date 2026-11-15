"""Ayar yükleme. Kök dizin YBS_HOME ile değiştirilebilir (VPS taşınabilirliği)."""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def project_root() -> Path:
    env = os.environ.get("YBS_HOME")
    if env:
        return Path(env).expanduser().resolve()
    # src/ybs_asistan/config.py -> proje kökü
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Paths:
    root: Path
    raw: Path
    work: Path
    reports: Path
    wiki: Path
    state_db: Path
    logs: Path

    def all_dirs(self) -> list[Path]:
        return [self.raw, self.work, self.reports, self.wiki, self.state_db.parent, self.logs]


@dataclass(frozen=True)
class Settings:
    root: Path
    paths: Paths
    raw: dict[str, Any] = field(repr=False)
    profile: dict[str, Any] = field(repr=False)
    source_file: Path

    @property
    def llm(self) -> dict[str, Any]:
        return self.raw.get("llm", {})

    @property
    def timezone(self) -> str:
        return self.raw.get("schedule", {}).get("timezone", "Europe/Istanbul")


def _read_toml(path: Path) -> dict[str, Any]:
    with path.open("rb") as fh:
        return tomllib.load(fh)


def load_settings(root: Path | None = None) -> Settings:
    root = root or project_root()
    cfg_dir = root / "config"
    settings_file = cfg_dir / "settings.toml"
    if not settings_file.exists():
        settings_file = cfg_dir / "settings.example.toml"
    data = _read_toml(settings_file)
    p = data.get("paths", {})

    def rp(key: str, default: str) -> Path:
        val = Path(p.get(key, default))
        return val if val.is_absolute() else (root / val)

    paths = Paths(
        root=root,
        raw=rp("raw", "raw"),
        work=rp("work", "work"),
        reports=rp("reports", "reports"),
        wiki=rp("wiki", "wiki"),
        state_db=rp("state_db", "state/ybs.sqlite3"),
        logs=rp("logs", "logs"),
    )
    profile_file = cfg_dir / "research_profile.toml"
    profile = _read_toml(profile_file) if profile_file.exists() else {}
    return Settings(root=root, paths=paths, raw=data, profile=profile, source_file=settings_file)
