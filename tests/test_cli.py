# this_file: tests/test_cli.py
"""Exercise the twat-cache dispatcher through python -m."""

import subprocess
import sys
from pathlib import Path

import pytest

from twat_cache import __version__
from twat_cache.__main__ import info
from twat_cache.stores import open_disk


@pytest.mark.parametrize(
    "command, status, expected",
    [
        ("version --verbose=false", 0, __version__),
        ("info --folder=2024_01", 0, "2024_01"),
        ("clear --folder=0", 0, "Cleared 0"),
        ("clear --foldr=X", 2, "--foldr"),
        ("clear -f=X", 2, "Unknown option"),
        ("clear --help", 0, "--folder"),
        ("clear --folder=. --help", 0, "--folder"),
        ("clear", 0, "Cleared {cache_dir}"),
    ],
)
def test_cli(command: str, status: int, expected: str, cache_dir: Path) -> None:
    assert info()["entries"] == 0
    open_disk(cache_dir)["keep"] = 1
    assert (info()["folder"], info()["entries"]) == (str(cache_dir), 1)
    argv = [sys.executable, "-m", "twat_cache", *command.split()]
    result = subprocess.run(
        argv, cwd=cache_dir, check=False, capture_output=True, text=True, timeout=60
    )
    assert result.returncode == status, result.stderr
    output = result.stderr if status else result.stdout
    assert expected.format(cache_dir=cache_dir) in output
    assert info()["entries"] == (0 if command == "clear" else 1)
