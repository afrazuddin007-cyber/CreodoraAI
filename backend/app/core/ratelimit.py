import time
from collections import defaultdict, deque


class SlidingWindowLimiter:
    """Small in-memory limiter. One server process only.

    Good enough for a single-instance deployment. Use Redis if the API
    is ever run on several instances.
    """

    def __init__(self) -> None:
        self._events: dict[str, deque] = defaultdict(deque)

    def _trim(self, key: str, window: float) -> deque:
        events = self._events[key]
        cutoff = time.monotonic() - window

        while events and events[0] < cutoff:
            events.popleft()

        return events

    def blocked(self, key: str, limit: int, window: float) -> bool:
        return len(self._trim(key, window)) >= limit

    def add(self, key: str) -> None:
        self._events[key].append(time.monotonic())

    def hit(self, key: str, limit: int, window: float) -> bool:
        """Record an event. Returns False when over the limit."""

        if self.blocked(key, limit, window):
            return False

        self.add(key)

        return True

    def clear(self, key: str | None = None) -> None:
        if key is None:
            self._events.clear()
        else:
            self._events.pop(key, None)


login_failures = SlidingWindowLimiter()
verify_hits = SlidingWindowLimiter()
