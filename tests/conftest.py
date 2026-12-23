# this_file: tests/conftest.py
"""Every test gets its own cache directory and leaves no open database behind."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from twat_cache import paths, stores


@pytest.fixture(autouse=True)
def cache_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    folder = tmp_path / "default"
    monkeypatch.setenv("TWAT_CACHE_DIR", str(folder))
    monkeypatch.setattr(paths, "_override", None)
    yield folder
    for disk in stores._disks.values():
        disk.close()
    stores._disks.clear()
