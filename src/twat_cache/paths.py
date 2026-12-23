# this_file: src/twat_cache/paths.py
"""Where disk caches live: ``set_cache_dir()``, ``TWAT_CACHE_DIR``, or the platform default."""

import os
from pathlib import Path

from platformdirs import user_cache_dir

_override: Path | None = None


def get_cache_dir() -> Path:
    """Return the default disk cache directory. It is not created here."""
    if _override is not None:
        return _override
    if env := os.environ.get("TWAT_CACHE_DIR"):
        return Path(env).expanduser()
    return Path(user_cache_dir("twat")) / "cache"


def set_cache_dir(path: str | Path) -> None:
    """Override the default disk cache directory for this process."""
    global _override
    _override = Path(path).expanduser()
