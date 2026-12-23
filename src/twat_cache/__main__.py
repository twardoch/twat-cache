# this_file: src/twat_cache/__main__.py
"""The ``twat-cache`` command line: ``version``, ``info`` and ``clear``."""

from pathlib import Path
from typing import Any

import fire

from twat_cache.__version__ import __version__
from twat_cache.paths import get_cache_dir
from twat_cache.stores import clear_cache, open_disk


def version() -> str:
    """Print the installed version."""
    return __version__


def info(folder: str | None = None) -> dict[str, Any]:
    """Show a disk cache directory, its entry count and its size."""
    path = Path(folder).expanduser() if folder else get_cache_dir()
    entries = size = 0
    if (path / "cache.db").exists():
        disk = open_disk(path)
        entries, size = len(disk), disk.volume()
    return {"folder": str(path), "entries": entries, "bytes": size}


def clear(folder: str | None = None) -> str:
    """Empty a disk cache directory (default: the twat cache directory)."""
    path = Path(folder).expanduser() if folder else get_cache_dir()
    clear_cache(path)
    return f"Cleared {path}"


def main() -> None:
    fire.Fire({"version": version, "info": info, "clear": clear}, name="twat-cache")


def version_cli() -> None:
    fire.Fire(version, name="twat-cache-version")


def info_cli() -> None:
    fire.Fire(info, name="twat-cache-info")


def clear_cli() -> None:
    fire.Fire(clear, name="twat-cache-clear")


if __name__ == "__main__":
    main()
