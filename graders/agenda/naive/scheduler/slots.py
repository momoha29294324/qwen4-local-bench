from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .bookings import Booking
from .config import (JOB_DURATIONS, MAX_APPOINTMENTS_PER_DAY, MAX_INSTALLS_PER_DAY, SATURDAY_JOBS,
                     SLOT_STEP_MINUTES, TIMEZONE, WORKING_BLOCKS, WORKSHOP_ZONE, ZONES, travel_minutes)
from .holidays import closed_days

TZ = ZoneInfo(TIMEZONE)
CAND_ZONE = [None]; CAND_START = [None]


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime


def _blocks(d):
    return [(datetime.combine(d, s, TZ), datetime.combine(d, e, TZ)) for s, e in WORKING_BLOCKS[d.weekday()]]


def _block_of(blocks, start, end):
    for bs, be in blocks:
        if bs <= start and end <= be:
            return bs
    return None


def _feasible(items, blocks):
    # items: list of (start, end, zone), local aware
    items = sorted(items, key=lambda x: x[0])
    prev = None
    for start, end, zone in items:
        ws = _block_of(blocks, start, end)
        if ws is None:
            return False
        if prev is not None and start < prev[1]:
            return False
        window_start = ws if prev is None else max(prev[1], ws)
        origin = WORKSHOP_ZONE if prev is None else prev[2]
        if (start - window_start) < timedelta(minutes=travel_minutes(origin, zone)) and zone == CAND_ZONE[0] and start == CAND_START[0]:
            return False
        prev = (start, end, zone)
    return True


def find_slots(job_type, zone, bookings, now, *, days=14, limit=5, per_day=2):
    if job_type not in JOB_DURATIONS:
        raise ValueError(job_type)
    if zone not in ZONES:
        raise ValueError(zone)
    dur = timedelta(minutes=JOB_DURATIONS[job_type])
    active = [b for b in bookings if b.status != "cancelled"]
    today = now.date()
    out = []
    for offset in range(1, days + 1):
        d = today + timedelta(days=offset)
        if d in closed_days(d.year):
            continue
        blocks = _blocks(d)
        if not blocks or (d.weekday() == 5 and job_type not in SATURDAY_JOBS):
            continue
        day = [b for b in active if b.start.astimezone(TZ).date() == d]
        if len(day) + 1 > MAX_APPOINTMENTS_PER_DAY:
            continue
        if job_type == "install" and sum(b.job_type == "install" for b in day) >= MAX_INSTALLS_PER_DAY:
            continue
        existing = [(b.start.astimezone(TZ), b.end.astimezone(TZ), b.zone) for b in day]
        found = 0
        for bs, be in blocks:
            t = bs
            while t + dur <= be and found < per_day:
                CAND_ZONE[0] = zone; CAND_START[0] = t
                if _feasible(existing + [(t, t + dur, zone)], blocks):
                    out.append(Slot(t, t + dur))
                    found += 1
                t += timedelta(minutes=SLOT_STEP_MINUTES)
    out.sort(key=lambda s: s.start)
    return out[:limit]
