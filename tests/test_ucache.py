# this_file: tests/test_ucache.py
"""Behaviour of the ``ucache`` decorator."""

import asyncio
import functools
import gc
import inspect
import math
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from twat_cache import clear_cache, get_cache_dir, set_cache_dir, ucache
from twat_cache.stores import open_disk

both = pytest.mark.parametrize("disk", [False, True], ids=["memory", "disk"])


def counting(calls: list[Any], **options: Any) -> Callable[..., Any]:
    @ucache(**options)
    def double(x: Any, y: int = 0) -> Any:
        calls.append((x, y))
        return x * 2

    return double


@both
def test_ucache_when_called_twice_then_function_runs_once(disk: bool) -> None:
    calls: list[Any] = []
    double = counting(calls, disk=disk)
    assert (double(2), double(2), double(3)) == (4, 4, 6)
    assert calls == [(2, 0), (3, 0)]
    assert tuple(double.cache_info()) == (1, 2)


def test_ucache_when_used_bare_then_wraps_the_function() -> None:
    calls: list[int] = []

    @ucache
    def square(x: int) -> int:
        """Square."""
        calls.append(x)
        return x * x

    assert (square(3), square(3), calls) == (9, 9, [3])
    assert (square.__name__, square.__doc__) == ("square", "Square.")


@both
async def test_ucache_when_async_then_caches_awaited_value(disk: bool) -> None:
    calls: list[int] = []

    @ucache(disk=disk)
    async def fetch(x: int) -> int:
        calls.append(x)
        await asyncio.sleep(0)
        return x + 1

    assert inspect.iscoroutinefunction(fetch)
    assert (await fetch(1), await fetch(1), calls) == (2, 2, [1])


async def test_ucache_when_async_raises_then_next_call_retries() -> None:
    calls: list[int] = []

    @ucache
    async def flaky() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise OSError("down")
        return "up"

    with pytest.raises(OSError, match="down"):
        await flaky()
    assert (await flaky(), await flaky(), len(calls)) == ("up", "up", 2)


@both
def test_ucache_when_function_raises_then_exception_is_not_cached(disk: bool) -> None:
    calls: list[int] = []

    @ucache(disk=disk)
    def flaky() -> str:
        calls.append(1)
        if len(calls) == 1:
            raise OSError("down")
        return "up"

    with pytest.raises(OSError, match="down"):
        flaky()
    assert (flaky(), flaky(), len(calls)) == ("up", "up", 2)


@both
def test_ucache_when_result_is_none_then_it_is_a_hit(disk: bool) -> None:
    calls: list[int] = []

    @ucache(disk=disk)
    def nothing() -> None:
        calls.append(1)

    assert nothing() is None
    assert nothing() is None
    assert (len(calls), nothing.cache_info().hits) == (1, 1)


@both
def test_ucache_when_ttl_passes_then_recomputes(disk: bool) -> None:
    calls: list[Any] = []
    double = counting(calls, ttl=0.2, disk=disk)
    double(1)
    double(1)
    time.sleep(0.3)
    double(1)
    assert len(calls) == 2


def test_ucache_when_maxsize_exceeded_then_evicts_least_recent() -> None:
    calls: list[Any] = []
    double = counting(calls, maxsize=2)
    for x in (1, 2, 1, 3):  # 2 is now the least recently used
        double(x)
    double(1)
    double(2)
    assert [x for x, _ in calls] == [1, 2, 3, 2]


def test_ucache_when_maxsize_is_omitted_then_keeps_1024_entries() -> None:
    calls: list[Any] = []
    double = counting(calls)
    for x in range(1025):
        double(x)
    double(1)
    double(0)
    assert len(calls) == 1026


def test_ucache_when_disk_then_value_persists_across_decorator_instances() -> None:
    calls: list[Any] = []
    assert counting(calls, disk=True)(5) == 10
    assert counting(calls, disk=True)(5) == 10
    assert len(calls) == 1


def test_ucache_when_two_functions_share_a_folder_then_no_collision(
    tmp_path: Path,
) -> None:
    @ucache(disk=True, folder=tmp_path / "shared")
    def first(x: int) -> str:
        return f"first {x}"

    @ucache(disk=True, folder=tmp_path / "shared")
    def second(x: int) -> str:
        return f"second {x}"

    assert (first(1), second(1), first(1), second(1)) == (
        "first 1",
        "second 1",
        "first 1",
        "second 1",
    )
    first.cache_clear()
    second(1)
    assert second.cache_info().hits == 2, "clearing one function keeps the other"
    assert (tmp_path / "shared" / "cache.db").exists()


@both
def test_ucache_when_arguments_are_unhashable_then_keys_on_contents(
    disk: bool,
) -> None:
    calls: list[Any] = []
    double = counting(calls, disk=disk)
    assert double([1]) == [1, 1]
    assert double([1]) == [1, 1]
    assert double([2]) == [2, 2]
    assert len(calls) == 2


def test_ucache_when_argument_cannot_be_keyed_then_type_error_names_key() -> None:
    double = counting([])
    with pytest.raises(TypeError, match="pass key="):
        double([threading.Lock()])


@both
def test_ucache_when_kwargs_order_differs_then_same_entry(disk: bool) -> None:
    calls: list[Any] = []
    double = counting(calls, disk=disk)
    double(x=1, y=2)
    double(y=2, x=1)
    assert len(calls) == 1


@both
def test_ucache_when_custom_key_then_it_decides_hits(disk: bool) -> None:
    calls: list[str] = []

    @ucache(disk=disk, key=lambda name, session: name)
    def load(name: str, session: object) -> str:
        calls.append(name)
        return name.upper()

    assert (load("a", object()), load("a", threading.Lock())) == ("A", "A")
    assert calls == ["a"]


@both
def test_cache_clear_when_called_then_entries_and_counters_reset(disk: bool) -> None:
    calls: list[Any] = []
    double = counting(calls, disk=disk)
    double(1)
    double(1)
    double.cache_clear()
    assert tuple(double.cache_info()) == (0, 0)
    double(1)
    assert len(calls) == 2


def test_clear_cache_when_no_folder_then_clears_every_cache() -> None:
    calls: list[Any] = []
    memory, disk = counting(calls), counting(calls, disk=True)
    memory(1)
    disk(2)
    clear_cache()
    memory(1)
    disk(2)
    assert len(calls) == 4


def test_clear_cache_when_folder_given_then_clears_only_that_folder(
    tmp_path: Path,
) -> None:
    calls: list[Any] = []
    here = counting(calls, disk=True, folder=tmp_path / "here")
    there = counting(calls, disk=True)
    here(1)
    there(2)
    clear_cache(tmp_path / "here")
    here(1)
    there(2)
    assert [x for x, _ in calls] == [1, 2, 1]


def test_clear_cache_when_folder_has_no_cache_then_creates_nothing(
    tmp_path: Path,
) -> None:
    clear_cache(tmp_path / "absent")
    assert not (tmp_path / "absent").exists()


def test_ucache_when_threads_share_it_then_counts_stay_consistent() -> None:
    double = counting([], maxsize=8)
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(double, [n % 16 for n in range(2000)]))
    assert results == [(n % 16) * 2 for n in range(2000)]
    assert sum(double.cache_info()) == 2000


def test_get_cache_dir_when_env_set_then_it_wins_over_platform_default(
    cache_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert get_cache_dir() == cache_dir
    monkeypatch.setattr("twat_cache.paths.user_cache_dir", lambda app: cache_dir / app)
    monkeypatch.delenv("TWAT_CACHE_DIR")
    assert get_cache_dir() == cache_dir / "twat" / "cache"


def test_set_cache_dir_when_called_after_decoration_then_disk_uses_it(
    tmp_path: Path,
) -> None:
    double = counting([], disk=True)
    set_cache_dir(tmp_path / "chosen")
    double(1)
    assert (tmp_path / "chosen" / "cache.db").exists()


@pytest.mark.parametrize(
    "options",
    [{"ttl": 0}, {"maxsize": 0}, {"maxsize": 5, "disk": True}, {"folder": "x"}],
)
def test_ucache_when_options_are_invalid_then_value_error(
    options: dict[str, Any],
) -> None:
    with pytest.raises(ValueError):
        ucache(**options)


def test_ucache_when_generator_then_type_error() -> None:
    def numbers() -> Any:
        yield 1

    with pytest.raises(TypeError, match="generators"):
        ucache(numbers)


def test_ucache_when_defined_in_a_script_then_disk_key_uses_the_file() -> None:
    def job() -> int:
        return 1

    job.__module__ = "__main__"
    cached = ucache(disk=True)(job)
    assert cached() == 1
    keys = list(open_disk(get_cache_dir()))
    assert __file__.encode() in keys[0]


class Named:
    """Picklable object whose bound method result depends on ``self``."""

    def __init__(self, name: str) -> None:
        self.name = name

    def get(self) -> str:
        return self.name


@pytest.mark.parametrize("key", [None, lambda: "same"], ids=["args", "custom-key"])
def test_ucache_when_bound_methods_of_two_objects_then_no_collision(
    key: Callable[..., str] | None,
) -> None:
    first = ucache(disk=True, key=key)(Named("p").get)
    second = ucache(disk=True, key=key)(Named("q").get)
    assert (first(), second()) == ("p", "q")
    assert ucache(disk=True, key=key)(Named("p").get)() == "p"


def test_ucache_when_bound_object_is_unpicklable_then_explains_class_body_key() -> None:
    class Local(Named):
        pass

    cached = ucache(disk=True, key=lambda: "same")(Local("p").get)
    with pytest.raises(TypeError, match=r"class body.*key="):
        cached()


def test_ucache_when_lambda_on_disk_then_type_error() -> None:
    with pytest.raises(TypeError, match="lambda"):
        ucache(disk=True)(lambda: "A")
    assert ucache(lambda: "B")() == "B"


@both
def test_ucache_when_result_is_nan_then_nan_comes_back(disk: bool) -> None:
    @ucache(disk=disk)
    def undefined() -> float:
        return float("nan")

    undefined()
    again = undefined()
    assert isinstance(again, float) and math.isnan(again)
    assert undefined.cache_info().hits == 1


def test_clear_cache_when_function_was_collected_then_its_entries_go() -> None:
    calls: list[Any] = []
    counting(calls, disk=True)(1)
    gc.collect()
    clear_cache()
    counting(calls, disk=True)(1)
    assert len(calls) == 2


@pytest.mark.parametrize("clear", ["every cache", "one function"])
def test_clear_when_cache_dir_changed_then_earlier_folder_is_emptied(
    tmp_path: Path, clear: str
) -> None:
    calls: list[Any] = []
    double = counting(calls, disk=True)
    set_cache_dir(tmp_path / "old")
    double(1)
    set_cache_dir(tmp_path / "new")
    clear_cache() if clear == "every cache" else double.cache_clear()
    set_cache_dir(tmp_path / "old")
    double(1)
    assert len(calls) == 2


async def test_ucache_when_object_has_async_call_then_caches_awaited_value() -> None:
    calls: list[int] = []

    class Fetch:
        async def __call__(self, x: int) -> int:
            calls.append(x)
            return x + 1

    fetch = ucache(Fetch())
    assert (await fetch(1), await fetch(1), calls) == (2, 2, [1])


async def test_ucache_when_sync_function_returns_future_then_reuses_it() -> None:
    @ucache
    def fetch() -> asyncio.Future[int]:
        return asyncio.get_running_loop().create_future()

    future = fetch()
    future.set_result(42)
    assert fetch() is future
    assert await fetch() == 42


async def test_ucache_when_decorator_hides_async_def_then_type_error() -> None:
    def passthrough(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def inner(*args: Any) -> Any:
            return func(*args)

        return inner

    async def fetch() -> int:
        return 1

    cached = ucache(passthrough(fetch))
    for _ in range(2):
        with pytest.raises(TypeError, match="markcoroutinefunction"):
            cached()
    marked = ucache(inspect.markcoroutinefunction(passthrough(fetch)))
    assert (await marked(), await marked()) == (1, 1)


def test_ucache_when_sync_decorator_runs_async_def_then_stays_sync() -> None:
    async def fetch() -> int:
        return 1

    @functools.wraps(fetch)
    def run() -> int:
        return asyncio.run(fetch())

    cached = ucache(run)
    assert (cached(), cached()) == (1, 1)


def test_ucache_when_partial_on_disk_then_type_error() -> None:
    with pytest.raises(TypeError, match="partial"):
        ucache(disk=True)(functools.partial(int, "2"))
    assert ucache(functools.partial(int, "2"))() == 2
