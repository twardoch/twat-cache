<!-- this_file: src_docs/api/index.md -->
# API

Everything is importable from `twat_cache`.

## `ucache`

```python
ucache(func=None, *, ttl: float | None = None, maxsize: int | None = None,
       disk: bool = False, folder: str | Path | None = None,
       key: Callable[..., Hashable] | None = None)
```

Use bare or with arguments, on functions, methods and coroutines. The wrapper has
`cache_clear()` and `cache_info()` (`hits`, `misses`).

- `ttl`: seconds; must be positive.
- `maxsize`: memory entries, default 1024. `ValueError` with `disk=True`.
- `folder`: needs `disk=True`.
- `key`: builds the key from the call's arguments.

`TypeError`: generators; with `disk=True`, lambdas and callables without a
qualified name; calls that return an awaitable from a function that does not look
async.

## `clear_cache(folder: str | Path | None = None) -> None`

`None` empties every cache made in this process (for disk caches, the entries of
those functions). A folder empties that whole disk cache.

## `get_cache_dir() -> Path`, `set_cache_dir(path: str | Path) -> None`

The default disk cache directory.

## `__version__`

## Command line

`twat-cache version`, `twat-cache info [--folder PATH]`,
`twat-cache clear [--folder PATH]`.
