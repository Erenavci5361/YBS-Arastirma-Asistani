"""Ham kaynak deposu: bir kez yaz, salt okunur yap, SHA-256 ile doğrula.

raw/ altına yazan tek kod yolu budur. Var olan dosyanın üzerine yazılmaz.
"""
from __future__ import annotations

import hashlib
import os
import stat
from pathlib import Path


class RawStoreError(RuntimeError):
    pass


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def store(raw_dir: Path, run_date: str, filename: str, data: bytes) -> tuple[Path, str]:
    """Ham içeriği raw/<tarih>/<sha12>_<ad> olarak kaydeder. Aynı içerik varsa onu döndürür."""
    digest = sha256_bytes(data)
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)[:120]
    target = raw_dir / run_date / f"{digest[:12]}_{safe}"
    if target.exists():
        if sha256_file(target) != digest:
            raise RawStoreError(f"Ham dosya bütünlüğü bozuk: {target}")
        return target, digest
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as fh:      # 'x': varsa hata, üzerine yazma yok
        fh.write(data)
    os.chmod(target, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    return target, digest


def verify(path: Path, expected_sha256: str) -> bool:
    return path.exists() and sha256_file(path) == expected_sha256
