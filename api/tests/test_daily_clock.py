import unittest
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from api.daily_clock import edition_day, seconds_to_rollover


class DailyClockTests(unittest.TestCase):
    def test_midnight_and_restart_before_rollover(self):
        day = date(2026, 12, 29)
        midnight = datetime.fromisoformat("2026-12-30T00:00:00+00:00")
        for offset in (-1, 0, 3600, 7199):
            now = midnight + timedelta(seconds=offset)
            self.assertEqual(edition_day(now), day)
            self.assertEqual(seconds_to_rollover(day, now), 7200 - offset)
        cutoff = midnight + timedelta(hours=2)
        self.assertEqual(edition_day(cutoff), date(2026, 12, 30))
        self.assertEqual(seconds_to_rollover(day, cutoff + timedelta(seconds=1)), 0)
        self.assertEqual(seconds_to_rollover(edition_day(cutoff), cutoff), 86400)

    def test_summer_time_does_not_move_utc_rollover(self):
        cutoff = datetime(2026, 7, 1, 3, tzinfo=ZoneInfo("Europe/London"))
        self.assertEqual(edition_day(cutoff - timedelta(seconds=1)), date(2026, 6, 30))
        self.assertEqual(edition_day(cutoff), date(2026, 7, 1))
