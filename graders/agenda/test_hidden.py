import unittest
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from scheduler.bookings import Booking, active_bookings
from scheduler.holidays import closed_days, easter_sunday, public_holidays
from scheduler.slots import find_slots

P = ZoneInfo("Europe/Paris")
U = timezone.utc


def L(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=P)


def bk(id, utc_iso, zone, job, status="confirmed"):
    return Booking(id=id, start=datetime.fromisoformat(utc_iso).replace(tzinfo=U), zone=zone, job_type=job, status=status)


def starts(slots):
    return [s.start.astimezone(P).replace(tzinfo=None) for s in slots]


def N(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi)


MON = datetime(2027, 6, 14, 9, 0, tzinfo=U)  # Monday 14 June 2027, 11:00 Paris


class Holidays(unittest.TestCase):
    def test_01_easter_dates(self):
        self.assertEqual(easter_sunday(2026), date(2026, 4, 5))
        self.assertEqual(easter_sunday(2027), date(2027, 3, 28))
        self.assertEqual(easter_sunday(2028), date(2028, 4, 16))
        self.assertEqual(easter_sunday(2038), date(2038, 4, 25))
        self.assertEqual(easter_sunday(2045), date(2045, 4, 9))

    def test_02_public_holidays_2027(self):
        self.assertEqual(public_holidays(2027), {
            date(2027, 1, 1), date(2027, 3, 29), date(2027, 5, 1), date(2027, 5, 8), date(2027, 5, 6),
            date(2027, 5, 17), date(2027, 7, 14), date(2027, 8, 15), date(2027, 11, 1), date(2027, 11, 11),
            date(2027, 12, 25)})

    def test_03_ascension_bridge(self):
        self.assertIn(date(2027, 5, 7), closed_days(2027))

    def test_04_armistice_bridge(self):
        self.assertIn(date(2027, 11, 12), closed_days(2027))

    def test_05_tuesday_holiday_closes_monday(self):
        self.assertIn(date(2029, 4, 30), closed_days(2029))

    def test_06_bridge_across_year_end(self):
        self.assertIn(date(2029, 12, 31), closed_days(2029))
        self.assertNotIn(date(2029, 12, 31), closed_days(2030))

    def test_07_closed_days_2027_exact(self):
        self.assertEqual(closed_days(2027), public_holidays(2027) | {date(2027, 5, 7), date(2027, 11, 12)})


class Basics(unittest.TestCase):
    def test_08_first_slot_needs_travel_from_workshop(self):
        self.assertEqual(starts(find_slots("quote", "N", [], MON))[:2], [N(2027, 6, 15, 8, 30), N(2027, 6, 15, 8, 45)])

    def test_09_no_repair_on_saturday(self):
        fri = datetime(2027, 6, 18, 10, 0, tzinfo=U)
        self.assertEqual(find_slots("repair", "C", [], fri, days=2), [])

    def test_10_quote_on_saturday_morning(self):
        fri = datetime(2027, 6, 18, 10, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", [], fri, days=1)), [N(2027, 6, 19, 9), N(2027, 6, 19, 9, 15)])

    def test_11_friday_install_only_full_morning(self):
        thu = datetime(2027, 6, 17, 10, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("install", "C", [], thu, days=1)), [N(2027, 6, 18, 8)])

    def test_12_install_far_zone_afternoon_only(self):
        self.assertEqual(starts(find_slots("install", "E", [], MON, days=1)), [N(2027, 6, 15, 14)])

    def test_13_repair_never_spans_lunch(self):
        got = starts(find_slots("repair", "C", [], MON, days=1, limit=100, per_day=100))
        expected = [N(2027, 6, 15, 8) + timedelta(minutes=15 * i) for i in range(9)] + \
                   [N(2027, 6, 15, 13, 30) + timedelta(minutes=15 * i) for i in range(11)]
        self.assertEqual(got, expected)

    def test_14_no_same_day(self):
        tue_morning = datetime(2027, 6, 15, 5, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", [], tue_morning))[0], N(2027, 6, 16, 8))

    def test_15_today_is_local_date(self):
        late = datetime(2027, 6, 14, 22, 30, tzinfo=U)  # already Tuesday 00:30 in Paris
        self.assertEqual(starts(find_slots("quote", "C", [], late))[0], N(2027, 6, 16, 8))

    def test_16_holiday_skipped(self):
        now = datetime(2027, 7, 13, 8, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", [], now))[0], N(2027, 7, 15, 8))

    def test_17_bridge_skipped(self):
        now = datetime(2027, 5, 5, 8, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", [], now))[0], N(2027, 5, 10, 8))


class WithBookings(unittest.TestCase):
    def test_18_travel_after_existing(self):
        b = [bk("r", "2027-06-15T06:00:00", "C", "repair")]  # 08:00-10:00 in Paris
        self.assertEqual(starts(find_slots("quote", "N", b, MON, days=1)), [N(2027, 6, 15, 10, 30), N(2027, 6, 15, 10, 45)])

    def test_19_next_must_stay_reachable_and_travel_table(self):
        b = [bk("q", "2027-06-15T08:00:00", "E", "quote")]
        self.assertEqual(starts(find_slots("quote", "N", b, MON, days=1)), [N(2027, 6, 15, 14, 15), N(2027, 6, 15, 14, 30)])

    def test_20_cancelled_ignored_by_find_slots(self):
        b = [bk("i", "2027-06-15T06:00:00", "C", "install", status="cancelled")]
        self.assertEqual(starts(find_slots("quote", "C", b, MON, days=1))[0], N(2027, 6, 15, 8))

    def test_21_active_bookings_drops_cancelled(self):
        raws = [{"id": "a", "start": "2027-06-15T06:00:00Z", "zone": "C", "job_type": "quote", "status": "confirmed"},
                {"id": "b", "start": "2027-06-15T09:00:00Z", "zone": "N", "job_type": "quote", "status": "cancelled"}]
        self.assertEqual([x.id for x in active_bookings(raws)], ["a"])

    def test_22_utc_conversion_summer_time(self):
        b = [bk("r", "2027-03-30T06:00:00", "C", "repair")]  # 08:00 in Paris (CEST)
        now = datetime(2027, 3, 29, 9, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", b, now, days=1)), [N(2027, 3, 30, 10), N(2027, 3, 30, 10, 15)])

    def test_23_utc_conversion_winter_time(self):
        b = [bk("r", "2027-03-26T07:00:00", "C", "repair")]  # 08:00 in Paris (CET)
        now = datetime(2027, 3, 25, 9, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", b, now, days=1)), [N(2027, 3, 26, 10), N(2027, 3, 26, 10, 15)])

    def test_24_max_three_per_day(self):
        b = [bk("1", "2027-06-15T06:00:00", "C", "quote"), bk("2", "2027-06-15T07:00:00", "C", "quote"),
             bk("3", "2027-06-15T11:30:00", "C", "quote")]
        self.assertEqual(starts(find_slots("quote", "C", b, MON))[0], N(2027, 6, 16, 8))

    def test_25_max_one_install_per_day(self):
        b = [bk("i", "2027-06-15T11:30:00", "C", "install")]
        self.assertEqual(starts(find_slots("install", "C", b, MON))[0], N(2027, 6, 16, 8))
        self.assertEqual(starts(find_slots("quote", "C", b, MON))[0], N(2027, 6, 15, 8))


class Output(unittest.TestCase):
    def test_26_sorted_limit_per_day(self):
        self.assertEqual(starts(find_slots("quote", "C", [], MON)), [
            N(2027, 6, 15, 8), N(2027, 6, 15, 8, 15), N(2027, 6, 16, 8), N(2027, 6, 16, 8, 15), N(2027, 6, 17, 8)])

    def test_27_per_day_one_includes_saturday(self):
        self.assertEqual(starts(find_slots("quote", "C", [], MON, per_day=1)), [
            N(2027, 6, 15, 8), N(2027, 6, 16, 8), N(2027, 6, 17, 8), N(2027, 6, 18, 8), N(2027, 6, 19, 9)])

    def test_28_days_horizon(self):
        fri = datetime(2027, 6, 18, 10, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "C", [], fri, days=3, per_day=1)), [N(2027, 6, 19, 9), N(2027, 6, 21, 8)])

    def test_29_winter_offset_and_duration(self):
        now = datetime(2027, 12, 6, 9, 0, tzinfo=U)
        s = find_slots("repair", "C", [], now)[0]
        self.assertEqual(s.start, L(2027, 12, 7, 8))
        self.assertEqual(s.start.utcoffset(), timedelta(hours=1))
        self.assertEqual(s.end - s.start, timedelta(minutes=120))

    def test_30_year_end_bridge_in_search(self):
        now = datetime(2029, 12, 28, 10, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("repair", "C", [], now))[0], N(2030, 1, 2, 8))



class Hard(unittest.TestCase):
    def test_31_between_two_bookings_exact_fit(self):
        b = [bk("a", "2027-06-15T06:00:00", "C", "quote"), bk("b", "2027-06-15T09:00:00", "S", "quote")]
        self.assertEqual(starts(find_slots("quote", "E", b, MON, days=1)), [N(2027, 6, 15, 9, 30), N(2027, 6, 15, 14)])

    def test_32_dst_end_offsets(self):
        now = datetime(2027, 10, 29, 10, 0, tzinfo=U)
        s = find_slots("quote", "C", [], now, per_day=1, limit=2)
        self.assertEqual(starts(s), [N(2027, 10, 30, 9), N(2027, 11, 2, 8)])
        self.assertEqual([x.start.utcoffset() for x in s], [timedelta(hours=2), timedelta(hours=1)])

    def test_33_unknown_inputs_raise(self):
        with self.assertRaises(ValueError):
            find_slots("paint", "C", [], MON)
        with self.assertRaises(ValueError):
            find_slots("quote", "Z", [], MON)

    def test_34_saturday_far_zone(self):
        fri = datetime(2027, 6, 18, 10, 0, tzinfo=U)
        self.assertEqual(starts(find_slots("quote", "E", [], fri, days=1)), [N(2027, 6, 19, 9, 30), N(2027, 6, 19, 9, 45)])

    def test_35_cancelled_not_counted_in_daily_limit(self):
        b = [bk("1", "2027-06-15T06:00:00", "C", "quote"), bk("2", "2027-06-15T07:00:00", "C", "quote"),
             bk("3", "2027-06-15T11:30:00", "C", "quote", status="cancelled")]
        self.assertEqual(starts(find_slots("quote", "C", b, MON))[0], N(2027, 6, 15, 10))

    def test_36_other_days_do_not_block(self):
        b = [bk("i", "2027-06-16T06:00:00", "C", "install")]
        self.assertEqual(starts(find_slots("install", "C", b, MON))[:3], [N(2027, 6, 15, 8), N(2027, 6, 15, 13, 30), N(2027, 6, 17, 8)])


if __name__ == "__main__":
    unittest.main()
