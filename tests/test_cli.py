# this_file: tests/test_cli.py
"""The ``version``, ``info`` and ``clear`` verbs."""

import subprocess
import sys
from pathlib import Path

from twat_cache import __version__, ucache
from twat_cache.__main__ import clear, info, version


def test_version_when_called_then_returns_package_version() -> None:
    assert version() == __version__


def test_info_and_clear_when_cache_has_entries_then_report_and_empty(
    cache_dir: Path,
) -> None:
    @ucache(disk=True)
    def one() -> int:
        return 1

    assert info()["entries"] == 0
    one()
    assert (info()["folder"], info()["entries"]) == (str(cache_dir), 1)
    assert clear() == f"Cleared {cache_dir}"
    assert info()["entries"] == 0


def test_cli_when_run_as_module_then_verbs_work() -> None:
    command = [sys.executable, "-m", "twat_cache", "version"]
    done = subprocess.run(
        command, check=False, capture_output=True, text=True, timeout=60
    )
    assert (done.returncode, done.stdout.strip()) == (0, __version__), done.stderr
