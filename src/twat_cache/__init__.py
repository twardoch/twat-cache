# this_file: src/twat_cache/__init__.py
"""twat-cache: one ``ucache`` decorator, two backends (memory and disk)."""

from twat_cache.__version__ import __version__
from twat_cache.cache import ucache
from twat_cache.paths import get_cache_dir, set_cache_dir
from twat_cache.stores import clear_cache

__all__ = ["__version__", "clear_cache", "get_cache_dir", "set_cache_dir", "ucache"]


def main() -> None:
    """Load the host only when invoked as a plugin."""
    from twat_cache.__main__ import main as cli_main

    cli_main()
