"""Random human-like pauses and duration helpers."""

import logging
import random
import time
from collections.abc import Callable

from config import Range

log = logging.getLogger(__name__)


def pause(delay: Range, reason: str = "") -> None:
    """Sleep for a random duration within `delay`."""
    seconds = random.uniform(*delay)
    log.debug("    ... %.1fs %s", seconds, reason)
    time.sleep(seconds)


def wait_until[T](probe: Callable[[], T], timeout: float, interval: float = 0.5) -> T | None:
    """Call `probe` until it returns something truthy, or return None after `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while True:
        result = probe()
        if result:
            return result
        if time.monotonic() > deadline:
            return None
        time.sleep(interval)


def parse_countdown(text: str) -> int:
    """Convert a countdown like '6:22' or '1:02:03' to seconds."""
    seconds = 0
    for part in text.split(":"):
        seconds = seconds * 60 + int(part)
    return seconds


def format_duration(seconds: float) -> str:
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes}m{secs:02d}s"
