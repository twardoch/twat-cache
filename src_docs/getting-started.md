<!-- this_file: src_docs/getting-started.md -->
# Getting started

```bash
pip install twat-cache
```

Python 3.12 or newer.

```python
from twat_cache import ucache

@ucache
def square(x: int) -> int:
    return x * x

square(4)
square(4)
square.cache_info()   # CacheInfo(hits=1, misses=1)
```

Add `ttl=60` to expire entries, `maxsize=10` to keep fewer of them, or
`disk=True` to keep results between runs:

```python
@ucache(disk=True, folder="reports", ttl=3600)
def report(year: int) -> dict:
    ...
```

A relative `folder` is relative to the working directory at decoration time.
Without `folder`, entries go to `get_cache_dir()`: `set_cache_dir()`, else
`TWAT_CACHE_DIR`, else the platform's user cache directory.

Async functions work the same way; the awaited value is cached.
