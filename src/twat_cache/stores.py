# this_file: src/twat_cache/stores.py
"""The two cache backends behind ``ucache``: memory (cachetools) and disk (diskcache)."""

import pickle  # nosec B403  # Only dumps cache keys.
import threading
import weakref
from collections.abc import Callable, Hashable
from pathlib import Path
from typing import Any, NamedTuple

import cachetools
import diskcache
from cachetools.keys import hashkey

from twat_cache.paths import get_cache_dir

DEFAULT_MAXSIZE = 1024
#: Returned by ``lookup`` when nothing is cached; ``None`` is a valid cached value.
MISS: Any = object()


class CacheInfo(NamedTuple):
    """Counters returned by ``cache_info()``."""

    hits: int
    misses: int


_stores: "weakref.WeakSet[Store]" = weakref.WeakSet()
_disks: dict[Path, diskcache.Cache] = {}
_disks_lock = threading.Lock()
# (folder, identity) of every disk entry written by this process.
_written: set[tuple[Path, str]] = set()


def open_disk(folder: Path) -> diskcache.Cache:
    """Return the process-wide diskcache handle for ``folder``."""
    folder = folder.resolve()
    with _disks_lock:
        if folder not in _disks:
            _disks[folder] = diskcache.Cache(str(folder))
        return _disks[folder]


def _evict(folder: Path, identity: str) -> None:
    if (folder / "cache.db").exists():  # never create a cache just to clear it
        open_disk(folder).evict(identity)


def _pickled(value: object, *, bound: bool = False) -> bytes:
    try:
        return pickle.dumps(value, protocol=5)
    except (pickle.PicklingError, TypeError, AttributeError) as error:
        advice = (
            "decorate the method in the class body and use key= to omit self"
            if bound
            else "pass key= or make the arguments picklable"
        )
        raise TypeError(f"cannot build a cache key ({error}); {advice}") from error


class Store:
    """Hit/miss counting shared by both backends."""

    def __init__(self, key: Callable[..., Hashable] | None) -> None:
        self.custom_key = key
        self.hits = self.misses = 0
        self.lock = threading.Lock()
        _stores.add(self)

    def lookup(self, key: Hashable) -> Any:
        with self.lock:
            value = self._get(key)
            if value is MISS:
                self.misses += 1
            else:
                self.hits += 1
            return value

    def clear(self) -> None:
        with self.lock:
            self._clear()
            self.hits = self.misses = 0

    def info(self) -> CacheInfo:
        with self.lock:
            return CacheInfo(self.hits, self.misses)

    def make_key(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Hashable:
        raise NotImplementedError

    def save(self, key: Hashable, value: Any) -> None:
        raise NotImplementedError

    def _get(self, key: Hashable) -> Any:
        raise NotImplementedError

    def _clear(self) -> None:
        raise NotImplementedError


class MemoryStore(Store):
    """LRU cache, or TTL cache when entries expire; guarded by the store lock."""

    def __init__(
        self,
        maxsize: int,
        ttl: float | None,
        key: Callable[..., Hashable] | None,
    ) -> None:
        super().__init__(key)
        self.data: cachetools.Cache[Hashable, Any] = (
            cachetools.LRUCache(maxsize)
            if ttl is None
            else cachetools.TTLCache(maxsize, ttl)
        )

    def make_key(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Hashable:
        if self.custom_key:
            return self.custom_key(*args, **kwargs)
        key = hashkey(*args, **kwargs)
        try:
            hash(key)
        except TypeError:  # lists, dicts and friends: key on their contents
            return _pickled((args, sorted(kwargs.items())))
        return key

    def save(self, key: Hashable, value: Any) -> None:
        with self.lock:
            self.data[key] = value

    def _get(self, key: Hashable) -> Any:
        return self.data.get(key, MISS)

    def _clear(self) -> None:
        self.data.clear()


class DiskStore(Store):
    """Entries in a diskcache folder, tagged with the function's identity."""

    def __init__(
        self,
        identity: str,
        folder: Path | None,
        ttl: float | None,
        key: Callable[..., Hashable] | None,
        owner: object = None,
    ) -> None:
        super().__init__(key)
        self.identity = identity
        # The object a bound method belongs to; its state is part of the key.
        self.owner = owner
        self.folder = folder
        self.ttl = ttl

    @property
    def disk(self) -> diskcache.Cache:
        # Resolved on use, so set_cache_dir() also affects already decorated functions.
        return open_disk(self.folder or get_cache_dir())

    def make_key(self, args: tuple[Any, ...], kwargs: dict[str, Any]) -> Hashable:
        if self.custom_key:
            parts: tuple[Any, ...] = (self.custom_key(*args, **kwargs),)
        else:
            parts = (args, sorted(kwargs.items()))
        return _pickled(
            (self.identity, self.owner, *parts), bound=self.owner is not None
        )

    def save(self, key: Hashable, value: Any) -> None:
        folder = (self.folder or get_cache_dir()).resolve()
        # Wrapped in a tuple: SQLite would store a bare NaN as NULL.
        open_disk(folder).set(key, (value,), expire=self.ttl, tag=self.identity)
        with _disks_lock:
            _written.add((folder, self.identity))

    def _get(self, key: Hashable) -> Any:
        stored = self.disk.get(key, default=MISS)
        return MISS if stored is MISS else stored[0]

    def _clear(self) -> None:
        with _disks_lock:
            folders = {f for f, identity in _written if identity == self.identity}
        folders.add((self.folder or get_cache_dir()).resolve())
        for folder in folders:
            _evict(folder, self.identity)


def clear_cache(folder: str | Path | None = None) -> None:
    """Empty one disk cache folder, or (``None``) every cache made in this process."""
    if folder is None:
        for store in list(_stores):
            store.clear()
        with _disks_lock:
            written = list(_written)
        for entry in written:  # includes functions already garbage-collected
            _evict(*entry)
        return
    path = Path(folder).expanduser()
    if (path / "cache.db").exists():  # never create a cache just to clear it
        open_disk(path).clear()
