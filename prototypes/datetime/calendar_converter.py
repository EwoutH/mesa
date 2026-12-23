"""Option C: a converter between dates and model time, separate from Mesa."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mesa import Model


class Calendar:
    """Convert between model time and dates.

    Use the step length as the unit where possible. The clock then counts whole
    numbers, so repeated steps don't build up rounding errors.
    """

    def __init__(self, start: datetime, unit: timedelta = timedelta(days=1)) -> None:
        """Create a calendar that is at ``start`` when the model time is 0."""
        self.start = start
        self.unit = unit

    def date(self, time: float) -> datetime:
        """Return the date of a model time, rounded to microseconds."""
        microseconds = time * (self.unit / timedelta(microseconds=1))
        return self.start + timedelta(microseconds=round(microseconds))

    def time(self, date: datetime) -> float:
        """Return the model time of a date."""
        return (date - self.start) / self.unit

    def duration(self, delta: timedelta) -> float:
        """Return a timedelta in time units."""
        return delta / self.unit

    def until_next_month(self, model: Model) -> float:
        """Return the time until the first of the next month, as a Schedule interval."""
        now = self.date(model.time)
        return self.time(start_of_next_month(now)) - model.time


def start_of_next_month(date: datetime) -> datetime:
    """Return midnight on the first day of the month after ``date``."""
    later = date.replace(day=1) + timedelta(days=32)
    return later.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
