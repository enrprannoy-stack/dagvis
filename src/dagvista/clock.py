"""Clock abstraction for render metadata."""

from datetime import datetime
from typing import Protocol


class Clock(Protocol):
    """Provides timezone-aware timestamps."""

    def now(self) -> datetime:
        """Return the current timestamp."""
        ...


class SystemClock:
    """Default system clock."""

    def now(self) -> datetime:
        """Return the current local timezone-aware timestamp."""
        return datetime.now().astimezone()
