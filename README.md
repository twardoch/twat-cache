<!-- this_file: README.md -->
# twat-cache

One decorator, `ucache`, that remembers what your function returned: in memory
(cachetools) or on disk (diskcache). Sync and async. Nothing to configure.

```bash
pip install twat-cache
```

## Use

```python
from twat_cache import ucache

@ucache                          # memory, 1024 entries, least recently used out
def square(x: int) -> int:
    return x * x

@ucache(maxsize=50, ttl=300)     # entries expire after five minutes
async def fetch(url: str) -> bytes:
    ...                          # the awaited value is cached, not the coroutine

@ucache(disk=True, ttl=86400)    # survives restarts
def slow_report(year: int) -> dict:
    ...

square.cache_info()              # CacheInfo(hits=0, misses=0)
square.cache_clear()
```

## Options

| Option | Meaning |
| --- | --- |
| `ttl` | Seconds an entry stays valid. Default: no expiry. |
| `maxsize` | Entries kept in memory, default 1024. Memory only. |
| `disk` | Store on disk instead of in memory. |
| `folder` | Disk cache directory. Needs `disk=True`. |
| `key` | `key(*args, **kwargs)` returning the cache key. |

## Behaviour

- `None` is cached like any other value. Exceptions are not cached.
- Lists, dicts and other unhashable arguments are keyed on their pickled
  contents. Arguments that cannot be pickled raise `TypeError`: pass `key=`.
- Disk entries are keyed on the function's module and qualified name plus the
  arguments, plus `self` or `cls` for a bound method. Two closures made by one
  factory share that name: give them separate folders or a `key`.
- `disk=True` rejects lambdas, `functools.partial` objects and other callables
  without a qualified name (`TypeError`).
- A function that returns a coroutine without looking async, such as an
  `async def` behind a plain decorator, raises `TypeError`: put `@ucache` directly
  on the `async def`, or use `inspect.markcoroutinefunction`.
- Disk keys and results must be picklable. To omit `self`, decorate the method
  in the class body and use `key=` to ignore `self`. If you decorate an already
  bound method, the disk key always includes the bound object, even with `key=`.
- Equal arguments can produce different pickles, for example sets of strings
  in processes with different hash seeds. A disk cache miss then recomputes
  the result. This costs time but never affects correctness.
- Disk reads and writes are blocking, also in async functions.
- The memory cache is thread-safe. Concurrent first calls may each run the
  function.
- Generators are rejected: they can be read only once.
- Disk caches are pickle files. Use only directories that you control.

## Where the disk cache lives

`set_cache_dir(path)`, else the `TWAT_CACHE_DIR` environment variable, else the
platform's user cache directory (`platformdirs.user_cache_dir("twat")/"cache"`).

```python
from twat_cache import clear_cache, get_cache_dir, set_cache_dir

set_cache_dir("/tmp/my-cache")
get_cache_dir()
clear_cache()                    # all this process cached, in any folder
clear_cache("/tmp/my-cache")     # one disk folder
```

## Command line

```bash
twat-cache version
twat-cache info --folder 2024_01 # folder, entry count, size in bytes
twat-cache clear                 # empty the default disk cache
twat-cache clear --folder PATH
twat-cache clear --help          # show help without clearing anything
```

Use `--folder` in full. Unknown options stop the command before it runs.
You can also use `twat cache`, `twat-cache-version`, `twat-cache-info` or `twat-cache-clear`.

## Upgrading from 2.x

The engine selection, `bcache`, `mcache`, `fcache`, `CacheContext`, the
configuration objects and the `cachebox`, `aiocache`, `klepto`, `joblib` and
`functools` backends are gone. Use `ucache`, with `disk=True` for persistence.

## Development

```bash
uvx hatch test
./build.sh
```

MIT licence.
