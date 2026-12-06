# artisan-scheduler

Proposes appointment slots for **Atelier Roux**, a one-technician bathroom renovation business in Lyon, France.

All business rules below are mandatory. When the code and this document disagree, **this document wins**.

## Public API

```python
from scheduler.holidays import easter_sunday, public_holidays, closed_days
from scheduler.bookings import Booking, parse_booking, active_bookings, load_bookings
from scheduler.slots import Slot, find_slots
```

- `easter_sunday(year: int) -> datetime.date`: Gregorian Easter Sunday.
- `public_holidays(year: int) -> set[datetime.date]`: the 11 French public holidays of that year (see below).
- `closed_days(year: int) -> set[datetime.date]`: every closed date (public holidays and bridge days) **falling within that calendar year**.
- `Booking`: an existing appointment. `start` is a timezone-aware datetime in UTC; `end` is derived from the job duration.
- `parse_booking(raw: dict) -> Booking`, `active_bookings(raws: list[dict]) -> list[Booking]` (parses and drops cancelled bookings), `load_bookings(path)`.
- `find_slots(job_type, zone, bookings, now, *, days=14, limit=5, per_day=2) -> list[Slot]`: see "Slot search".
- `Slot(start, end)`: timezone-aware datetimes in **Europe/Paris**.

## Time zone

The business runs on **Europe/Paris** local time (CET, UTC+1 in winter; CEST, UTC+2 in summer, with the usual daylight saving changes on the last Sunday of March and of October). Stored bookings and `now` are timezone-aware datetimes (bookings are stored in UTC). Every rule about days and hours below uses **local time**.

## Working hours (local time)

| Day | Working blocks |
|---|---|
| Monday to Thursday | 08:00–12:00 and 13:30–18:00 |
| Friday | 08:00–12:00 and 13:30–17:00 |
| Saturday | 09:00–12:00 (only `quote` appointments are allowed on Saturday) |
| Sunday | closed |

## Closed days

**Public holidays** (11 per year): 1 January, Easter Monday (Easter Sunday + 1 day), 1 May, 8 May, Ascension Day (Easter Sunday + 39 days), Whit Monday (Easter Sunday + 50 days), 14 July, 15 August, 1 November, 11 November, 25 December.

**Bridge days**: when a public holiday falls on a **Tuesday**, the Monday before it is also closed; when a public holiday falls on a **Thursday**, the Friday after it is also closed. A bridge day can fall in a different calendar year than its holiday (for example, a Tuesday 1 January closes the Monday 31 December of the previous year); `closed_days(year)` must include every closed date of `year`, whatever year its holiday is in.

No appointment can take place on a closed day.

## Jobs

| `job_type` | Duration |
|---|---|
| `quote` | 60 minutes |
| `repair` | 120 minutes |
| `install` | 240 minutes |

Limits per local date: at most **3 appointments** in total and at most **1 `install`**, counting the existing active bookings that start on that date plus the new one.

## Zones and travel

The technician starts every day at the workshop, located in zone `C`. Travel times in minutes (the table is symmetric):

| from \ to | C | N | S | E |
|---|---|---|---|---|
| **C** | 0 | 20 | 25 | 30 |
| **N** | 20 | 0 | 40 | 35 |
| **S** | 25 | 40 | 0 | 30 |
| **E** | 30 | 35 | 30 | 0 |

## Feasibility of a day schedule

A day schedule is the list of that day's appointments (existing active bookings plus the candidate), sorted by start time. It is feasible when **all** of these hold:

1. Every appointment lies entirely inside a single working block (an appointment never spans the lunch break or the end of the day). Appointments never overlap (an appointment may start exactly when the previous one ends).
2. For every appointment `B` in working block `W`, let `A` be the appointment just before it on that day (if any). The **travel window** starts at `max(A.end, W.start)` — or at `W.start` when `B` is the first appointment of the day — and ends at `B.start`. Its length must be at least the travel time from `A`'s zone (from zone `C`, the workshop, when `B` is the first appointment of the day) to `B`'s zone. In other words, travel happens inside working hours, never during lunch, and never during another appointment.

A candidate is valid only if the whole day schedule stays feasible (adding it must not make the next appointment unreachable). You can assume that the existing active bookings already form a feasible schedule.

## Slot search: `find_slots(job_type, zone, bookings, now, *, days=14, limit=5, per_day=2)`

- Bookings whose `status` is `"cancelled"` are ignored. Other bookings are active.
- The search covers `days` consecutive **local** dates, starting the day after the local date of `now` (no same-day appointments). For example, with `days=1` only tomorrow is searched.
- Candidate start times are on a 15-minute grid in local time (minute 00, 15, 30 or 45).
- For each date, keep only the `per_day` earliest valid start times.
- Return all kept slots sorted by start time, truncated to `limit` items. `Slot.end` is `Slot.start` plus the job duration. Both are aware datetimes in Europe/Paris.
- Raise `ValueError` for an unknown `job_type` or `zone`.

## Data

`data/bookings.example.json` shows the raw booking format: `id`, `start` (ISO 8601 in UTC, with a `Z` suffix), `zone`, `job_type` and `status` (`"confirmed"` or `"cancelled"`).
