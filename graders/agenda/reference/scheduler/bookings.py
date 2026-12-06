"""Existing bookings."""
import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from .config import JOB_DURATIONS


@dataclass(frozen=True)
class Booking:
    id: str
    start: datetime  # timezone-aware, UTC
    zone: str
    job_type: str
    status: str = "confirmed"

    @property
    def end(self) -> datetime:
        return self.start + timedelta(minutes=JOB_DURATIONS[self.job_type])


def parse_booking(raw: dict) -> Booking:
    start = datetime.fromisoformat(raw["start"].replace("Z", "+00:00")).astimezone(timezone.utc)
    return Booking(
        id=raw["id"],
        start=start,
        zone=raw["zone"],
        job_type=raw["job_type"],
        status=raw.get("status", "confirmed"),
    )


def active_bookings(raws: list[dict]) -> list[Booking]:
    """Parse raw bookings and drop the cancelled ones."""
    bookings = [parse_booking(raw) for raw in raws]
    return [b for b in bookings if b.status != "cancelled"]


def load_bookings(path) -> list[Booking]:
    with open(path, encoding="utf-8") as f:
        return active_bookings(json.load(f))
