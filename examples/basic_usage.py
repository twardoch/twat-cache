# this_file: examples/basic_usage.py
"""Memory, disk and async caching with ``ucache``."""

import asyncio
import tempfile

from twat_cache import ucache


@ucache(maxsize=100, ttl=60)
def square(x: int) -> int:
    print(f"computing square({x})")
    return x * x


@ucache
async def shout(text: str) -> str:
    print(f"computing shout({text!r})")
    return text.upper()


async def main() -> None:
    print(square(4), square(4), square.cache_info())
    print(await shout("hi"), await shout("hi"))
    with tempfile.TemporaryDirectory() as folder:

        @ucache(disk=True, folder=folder)
        def cube(x: int) -> int:
            print(f"computing cube({x})")
            return x**3

        print(cube(3), cube(3), cube.cache_info())


if __name__ == "__main__":
    asyncio.run(main())
