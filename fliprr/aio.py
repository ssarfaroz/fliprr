"""asyncio helpers that behave the same on Python 3.10 and newer."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable
from typing import TypeVar

T = TypeVar("T")


async def with_timeout(aw: Awaitable[T], timeout: float | None) -> T:
    """Like ``asyncio.wait_for``, but never swallows a cancellation.

    On Python < 3.12, ``wait_for`` returns the inner result instead of
    raising ``CancelledError`` when the outer task is cancelled at the moment
    the inner one finishes. A worker loop then never stops, and shutdown hangs.
    """
    task = asyncio.ensure_future(aw)
    try:
        done, _ = await asyncio.wait({task}, timeout=timeout)
    except asyncio.CancelledError:
        task.cancel()
        raise
    if not done:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        raise asyncio.TimeoutError()
    return task.result()


async def cancel_and_wait(tasks: list[asyncio.Task], timeout: float = 5.0) -> None:
    """Cancel tasks and wait for them; re-cancel any that swallowed it."""
    deadline = asyncio.get_running_loop().time() + timeout
    pending = [t for t in tasks if not t.done()]
    while pending:
        for task in pending:
            task.cancel()
        left = deadline - asyncio.get_running_loop().time()
        if left <= 0:
            return
        await asyncio.wait(pending, timeout=min(0.5, left))
        pending = [t for t in pending if not t.done()]
    await asyncio.gather(*tasks, return_exceptions=True)
