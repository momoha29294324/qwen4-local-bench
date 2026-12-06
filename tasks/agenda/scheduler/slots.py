"""Slot search. See README.md."""
from dataclasses import dataclass
from datetime import datetime

from .bookings import Booking


@dataclass(frozen=True)
class Slot:
    start: datetime  # timezone-aware, Europe/Paris
    end: datetime


def find_slots(job_type: str, zone: str, bookings: list[Booking], now: datetime, *,
               days: int = 14, limit: int = 5, per_day: int = 2) -> list[Slot]:
    raise NotImplementedError
