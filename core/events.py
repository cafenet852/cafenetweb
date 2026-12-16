"""Thread-safe in-process event bus (pub/sub) for UI<->core communication."""

from __future__ import annotations

import threading
from collections import defaultdict
from collections.abc import Callable

EventHandler = Callable[..., None]


class EventBus:
    """Simple synchronous event bus.

    Subscribers are called on the thread that publishes. For cross-thread
    communication (e.g. worker -> Qt GUI), use the Qt-aware bridge in the UI
    layer (see `ui/widgets/event_bridge.py`).
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)
        self._lock = threading.RLock()

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        with self._lock:
            self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        with self._lock:
            handlers = self._handlers.get(event_type, [])
            if handler in handlers:
                handlers.remove(handler)

    def publish(self, event_type: str, *args, **kwargs) -> None:
        with self._lock:
            handlers = list(self._handlers.get(event_type, []))
        for handler in handlers:
            try:
                handler(*args, **kwargs)
            except Exception:  # pragma: no cover - never let one handler kill others
                # Handler errors are logged by the caller layer; swallowing here
                # keeps the bus resilient.
                pass

    def clear(self) -> None:
        with self._lock:
            self._handlers.clear()


# Module-level default bus for convenience.
default_bus = EventBus()
