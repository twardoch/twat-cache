# this_file: src/twat_cache/cache.py
"""``ucache``: memoise sync and async functions in memory or on disk."""

import functools
import inspect
from collections.abc import Callable, Hashable
from pathlib import Path
from typing import Any, overload

from twat_cache.stores import (
    DEFAULT_MAXSIZE,
    MISS,
    DiskStore,
    MemoryStore,
    Store,
)


def _identity(func: Callable[..., Any]) -> str:
    """Module and qualified name; scripts run as ``__main__`` use their file path."""
    module = func.__module__
    if module == "__main__" and (code := getattr(func, "__code__", None)):
        module = code.co_filename
    return f"{module}:{func.__qualname__}"


def _is_async(func: Callable[..., Any]) -> bool:
    """True for coroutine functions and objects with an ``async def __call__``."""
    return inspect.iscoroutinefunction(func) or inspect.iscoroutinefunction(
        type(func).__call__
    )


def _reject_awaitable(value: object) -> None:
    """A sync function that returns an awaitable would cache a single-use object."""
    if not inspect.isawaitable(value):
        return
    if inspect.iscoroutine(value):
        value.close()
    raise TypeError(
        "ucache got an awaitable from a function that does not look async; put "
        "@ucache directly on the async def, or mark the function with "
        "inspect.markcoroutinefunction"
    )


def _disk_store(
    func: Callable[..., Any],
    folder: Path | None,
    ttl: float | None,
    key: Callable[..., Hashable] | None,
) -> DiskStore:
    """A disk store, only for functions whose identity survives a restart."""
    name = getattr(func, "__qualname__", None)
    if name is None:
        raise TypeError(
            f"disk=True needs a function or method, not {type(func).__name__}: "
            "it has no qualified name to key on"
        )
    if "<lambda>" in name:
        raise TypeError("disk=True cannot tell lambdas apart; use a def")
    owner = getattr(inspect.unwrap(func), "__self__", None)
    if inspect.ismodule(owner):  # builtins such as len
        owner = None
    return DiskStore(_identity(func), folder, ttl, key, owner)


def _wrap(func: Callable[..., Any], store: Store) -> Callable[..., Any]:
    if inspect.isgeneratorfunction(func) or inspect.isasyncgenfunction(func):
        raise TypeError("ucache cannot cache generators: they can be read only once")

    wrapper: Any
    if _is_async(func):

        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            key = store.make_key(args, kwargs)
            value = store.lookup(key)
            if value is MISS:
                value = await func(*args, **kwargs)
                store.save(key, value)
            return value

        wrapper = async_wrapper
    else:

        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            key = store.make_key(args, kwargs)
            value = store.lookup(key)
            if value is MISS:
                value = func(*args, **kwargs)
                _reject_awaitable(value)
                store.save(key, value)
            return value

        wrapper = sync_wrapper
    functools.update_wrapper(wrapper, func)
    wrapper.cache_clear = store.clear
    wrapper.cache_info = store.info
    return wrapper


@overload
def ucache[F: Callable[..., Any]](func: F) -> F: ...


@overload
def ucache[F: Callable[..., Any]](
    func: None = None,
    *,
    ttl: float | None = None,
    maxsize: int | None = None,
    disk: bool = False,
    folder: str | Path | None = None,
    key: Callable[..., Hashable] | None = None,
) -> Callable[[F], F]: ...


def ucache(
    func: Callable[..., Any] | None = None,
    *,
    ttl: float | None = None,
    maxsize: int | None = None,
    disk: bool = False,
    folder: str | Path | None = None,
    key: Callable[..., Hashable] | None = None,
) -> Callable[..., Any]:
    """Cache a function's results; use bare (``@ucache``) or with arguments.

    Args:
        func: the function, when used bare.
        ttl: seconds an entry stays valid; ``None`` keeps it until evicted.
        maxsize: entries kept in memory (default 1024). Memory cache only.
        disk: persist results with diskcache instead of keeping them in memory.
        folder: disk cache directory (default ``get_cache_dir()``). Disk only.
        key: builds the cache key from the call's arguments.

    Exceptions are not cached. The wrapper has ``cache_clear()`` and
    ``cache_info()``.
    """
    if ttl is not None and ttl <= 0:
        raise ValueError("ttl must be positive")
    if maxsize is not None and (maxsize < 1 or disk):
        raise ValueError("maxsize must be at least 1 and applies to memory caches only")
    if folder is not None and not disk:
        raise ValueError("folder needs disk=True")
    path = None if folder is None else Path(folder).expanduser().resolve()

    def decorate(target: Callable[..., Any]) -> Callable[..., Any]:
        store: Store = (
            _disk_store(target, path, ttl, key)
            if disk
            else MemoryStore(maxsize or DEFAULT_MAXSIZE, ttl, key)
        )
        return _wrap(target, store)

    return decorate if func is None else decorate(func)
