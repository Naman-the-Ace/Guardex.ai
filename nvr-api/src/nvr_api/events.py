"""In-memory ring buffer of system events."""
from __future__ import annotations

import collections
import datetime

from .models import Event

MAX_EVENTS = 1000

_buffer: collections.deque[Event] = collections.deque(maxlen=MAX_EVENTS)


def now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H.%M.%S")


def add(camera: str | None, event: str, message: str) -> None:
    _buffer.append(Event(time=now_iso(), camera=camera, event=event, message=message))


def recent(limit: int = 50) -> list[Event]:
    return list(_buffer)[-limit:]
