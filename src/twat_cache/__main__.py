# this_file: src/twat_cache/__main__.py
"""The ``twat-cache`` command line: ``version``, ``info`` and ``clear``."""

from functools import partial
from pathlib import Path

from twat.common.cli import run_cli

from twat_cache import __version__, clear_cache, get_cache_dir
from twat_cache.stores import open_disk


def version() -> str:
    """Print the installed version."""
    return __version__


def info(folder: str | None = None) -> dict[str, str | int]:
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
    run_cli({"version": version, "info": info, "clear": clear}, name="twat-cache")


version_cli = partial(run_cli, version, name="twat-cache-version")
info_cli = partial(run_cli, info, name="twat-cache-info")
clear_cli = partial(run_cli, clear, name="twat-cache-clear")


if __name__ == "__main__":
    main()
