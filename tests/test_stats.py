import datetime
import unittest

from timecard import stats

DAY = datetime.date(2026, 3, 24)


def log(task, start, end, day=DAY):
    return {"task": task, "start": f"{day}T{start}:00", "end": f"{day}T{end}:00"}


class StatsTest(unittest.TestCase):
    def test_minutes_by_task_only_counts_that_day_largest_first(self):
        logs = [
            log("Email", "09:00", "09:20"),
            log("Deep work", "10:00", "11:30"),
            log("Email", "13:00", "13:10"),
            log("Deep work", "10:00", "12:00", day=DAY - datetime.timedelta(days=1)),
        ]
        self.assertEqual(stats.minutes_by_task(logs, DAY), {"Deep work": 90, "Email": 30})

    def test_minutes_by_task_over_several_days_or_all_time(self):
        logs = [
            log("Email", "09:00", "09:20"),
            log("Email", "09:00", "09:10", day=DAY - datetime.timedelta(days=6)),
            log("Email", "09:00", "09:40", day=DAY - datetime.timedelta(days=7)),
        ]
        self.assertEqual(stats.minutes_by_task(logs, DAY, days=7), {"Email": 30})
        self.assertEqual(stats.minutes_by_task(logs, DAY, days=None), {"Email": 70})

    def test_running_task_counts_up_to_now(self):
        now = datetime.datetime(2026, 3, 24, 15, 45)
        running = ("Writing", datetime.datetime(2026, 3, 24, 15, 0))
        totals = stats.minutes_by_task([log("Writing", "09:00", "09:30")], DAY, running, now)
        self.assertEqual(totals, {"Writing": 75})

    def test_minutes_by_day_covers_every_day_oldest_first(self):
        logs = [log("A", "09:00", "10:00"), log("B", "09:00", "09:30", day=DAY - datetime.timedelta(days=2))]
        days = stats.minutes_by_day(logs, DAY, days=3)
        self.assertEqual(
            days,
            [(DAY - datetime.timedelta(days=2), 30), (DAY - datetime.timedelta(days=1), 0), (DAY, 60)],
        )

    def test_recent_tasks_newest_first_without_repeats(self):
        logs = [log("A", "09:00", "09:10"), log("B", "10:00", "10:10"), log("A", "11:00", "11:10"), log("C", "08:00", "08:10")]
        self.assertEqual(stats.recent_tasks(logs), ["A", "B", "C"])

    def test_bad_entries_are_skipped(self):
        logs = [{"task": "broken"}, {"task": "x", "start": "nope", "end": "nope"}, log("ok", "09:00", "09:05")]
        self.assertEqual(stats.minutes_by_task(logs, DAY), {"ok": 5})

    def test_fmt_minutes(self):
        self.assertEqual(stats.fmt_minutes(12), "12m")
        self.assertEqual(stats.fmt_minutes(90.4), "1h 30m")
        self.assertEqual(stats.fmt_minutes(0), "0m")


if __name__ == "__main__":
    unittest.main()
