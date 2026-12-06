import unittest
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from scheduler.bookings import parse_booking
from scheduler.holidays import closed_days
from scheduler.slots import find_slots

PARIS = ZoneInfo("Europe/Paris")


class VisibleTests(unittest.TestCase):
    def test_fixed_holidays_2027(self):
        closed = closed_days(2027)
        for d in (date(2027, 1, 1), date(2027, 7, 14), date(2027, 12, 25)):
            self.assertIn(d, closed)

    def test_parse_booking_is_utc(self):
        b = parse_booking({"id": "x", "start": "2027-06-15T06:00:00Z", "zone": "C", "job_type": "quote"})
        self.assertEqual(b.start, datetime(2027, 6, 15, 6, 0, tzinfo=timezone.utc))
        self.assertEqual(b.end - b.start, timedelta(minutes=60))

    def test_quote_empty_calendar_zone_c(self):
        now = datetime(2027, 6, 14, 9, 0, tzinfo=timezone.utc)  # Monday
        slots = find_slots("quote", "C", [], now)
        self.assertEqual(len(slots), 5)
        self.assertEqual(slots[0].start, datetime(2027, 6, 15, 8, 0, tzinfo=PARIS))
        self.assertEqual(slots[0].end, datetime(2027, 6, 15, 9, 0, tzinfo=PARIS))

    def test_never_on_sunday(self):
        now = datetime(2027, 6, 14, 9, 0, tzinfo=timezone.utc)
        slots = find_slots("quote", "C", [], now, days=14, limit=100, per_day=1)
        self.assertTrue(slots)
        for s in slots:
            self.assertNotEqual(s.start.astimezone(PARIS).weekday(), 6)

    def test_output_is_paris_time(self):
        now = datetime(2027, 6, 14, 9, 0, tzinfo=timezone.utc)
        s = find_slots("quote", "C", [], now)[0]
        self.assertEqual(s.start.utcoffset(), timedelta(hours=2))


if __name__ == "__main__":
    unittest.main()
