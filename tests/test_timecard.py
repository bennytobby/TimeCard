import contextlib
import datetime
import io
import json
import os
import tempfile
import unittest

from timecard.cli import main
from timecard.logger import Logger
from timecard.tracker import TimeTracker


class TimeCardTest(unittest.TestCase):
    def setUp(self):
        # Every test gets its own data folder and working folder, so nothing
        # touches ~/.timecard or leaves export files in the repo.
        self._tmp = tempfile.TemporaryDirectory()
        self.home = self._tmp.name
        self._old_home = os.environ.get("TIMECARD_HOME")
        os.environ["TIMECARD_HOME"] = self.home
        self._old_cwd = os.getcwd()
        os.chdir(self.home)

        self.test_log_file = os.path.join(self.home, "test_logs.json")
        self.test_paused_file = os.path.join(self.home, "test_paused.json")
        self.logger = Logger(filename=self.test_log_file)
        self.tracker = TimeTracker()
        self.tracker.logger = self.logger
        self.tracker.paused_file = self.test_paused_file

    def tearDown(self):
        os.chdir(self._old_cwd)
        if self._old_home is None:
            os.environ.pop("TIMECARD_HOME", None)
        else:
            os.environ["TIMECARD_HOME"] = self._old_home
        self._tmp.cleanup()

    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(list(args))
        return out.getvalue()

    def test_logging(self):
        start = datetime.datetime.now()
        end = start + datetime.timedelta(minutes=25)
        self.logger.append_log("TestTask", start, end)
        logs = self.logger.load_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["task"], "TestTask")

    def test_pause_and_resume(self):
        self.tracker.start_task("TestTask")
        self.tracker.pause_task()
        self.assertTrue(os.path.exists(self.test_paused_file))
        self.tracker.resume_task()
        # Task should be resumed, so paused file should no longer exist
        self.assertFalse(os.path.exists(self.test_paused_file))

    def test_export_csv(self):
        start = datetime.datetime.now()
        end = start + datetime.timedelta(minutes=10)
        self.logger.append_log("ExportTest", start, end)
        self.logger.export_logs("csv")
        self.assertTrue(os.path.exists("export.csv"))

    def test_export_json(self):
        start = datetime.datetime.now()
        end = start + datetime.timedelta(minutes=10)
        self.logger.append_log("ExportTest", start, end)
        self.logger.export_logs("json")
        self.assertTrue(os.path.exists("export.json"))

    def test_data_lives_in_timecard_home(self):
        tracker = TimeTracker()
        self.assertEqual(os.path.dirname(tracker.state_file), self.home)
        self.assertEqual(os.path.dirname(tracker.logger.filename), self.home)

    def test_status_with_nothing_tracked(self):
        # Used to crash: TimeTracker never set paused_file.
        self.assertIn("No task is currently being tracked", self.run_cli("status"))

    def test_pause_and_resume_across_commands(self):
        # Each `timecard` command is a new process, so state must survive
        # between separate TimeTracker instances.
        self.run_cli("start", "Write report")
        self.run_cli("pause")
        self.assertIn("Paused task: Write report", self.run_cli("status"))
        self.run_cli("resume")
        self.assertIn("Currently tracking: Write report", self.run_cli("status"))
        self.run_cli("stop")
        self.assertIn("Write report", self.run_cli("summary"))

    def test_paused_time_is_not_counted(self):
        tracker = TimeTracker()
        tracker.start_task("Focus")
        tracker.start_time -= datetime.timedelta(minutes=30)  # worked 30 minutes
        tracker.pause_task()

        # Come back an hour later: the hour away must not count.
        paused = os.path.join(self.home, "paused_task.json")
        with open(paused) as f:
            data = json.load(f)
        data["paused_at"] = (datetime.datetime.fromisoformat(data["paused_at"]) - datetime.timedelta(hours=1)).isoformat()
        with open(paused, "w") as f:
            json.dump(data, f)

        tracker = TimeTracker()
        tracker.resume_task()
        tracker.stop_task()
        logs = Logger().load_logs()
        total = sum(
            (datetime.datetime.fromisoformat(l["end"]) - datetime.datetime.fromisoformat(l["start"])).total_seconds()
            for l in logs
        )
        self.assertEqual(len(logs), 2)
        self.assertAlmostEqual(total / 60, 30, delta=0.5)

    def test_stop_while_paused_ends_the_task(self):
        self.run_cli("start", "Errand")
        self.run_cli("pause")
        self.assertIn("Stopped paused task 'Errand'", self.run_cli("stop"))
        self.assertIn("No task is currently being tracked", self.run_cli("status"))
        self.assertEqual(len(Logger().load_logs()), 1)

    def log_session(self, task, days_ago, minutes):
        """Save a session that started at 00:01 `days_ago` days back."""
        day = datetime.date.today() - datetime.timedelta(days=days_ago)
        start = datetime.datetime.combine(day, datetime.time(0, 1))
        Logger().append_log(task, start, start + datetime.timedelta(minutes=minutes))

    def test_visualize_save_writes_png(self):
        self.log_session("Deep work", 0, 90)
        chart = os.path.join(self.home, "chart.png")
        self.assertIn("Chart saved", self.run_cli("visualize", "--save", chart))
        with open(chart, "rb") as f:
            self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n")

    def test_summary_shows_only_today_by_default(self):
        self.log_session("Today task", 0, 90)
        self.log_session("Yesterday task", 1, 45)
        out = self.run_cli("summary")
        self.assertIn("Time summary: today", out)
        self.assertIn("Today task", out)
        self.assertIn("1h 30m", out)
        self.assertNotIn("Yesterday task", out)
        self.assertNotIn("minutes", out)
        self.assertIn("Total", out)

    def test_summary_all_includes_yesterday(self):
        self.log_session("Today task", 0, 90)
        self.log_session("Yesterday task", 1, 45)
        out = self.run_cli("summary", "--all")
        self.assertIn("Time summary: all time", out)
        self.assertIn("Today task", out)
        self.assertIn("Yesterday task", out)
        self.assertIn("45m", out)
        self.assertIn("2h 15m", out)  # the total

    def test_summary_week_covers_the_last_7_days(self):
        self.log_session("This week", 6, 30)
        self.log_session("Last week", 7, 30)
        out = self.run_cli("summary", "--week")
        self.assertIn("Time summary: last 7 days", out)
        self.assertIn("This week", out)
        self.assertNotIn("Last week", out)
        self.assertIn("By day:", out)

    def test_summary_with_nothing_today_points_to_wider_ranges(self):
        self.log_session("Yesterday task", 1, 45)
        out = self.run_cli("summary")
        self.assertIn("Nothing logged today", out)
        self.assertNotIn("Yesterday task", out)

    def test_week_and_all_cannot_be_combined(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            main(["summary", "--week", "--all"])

    def test_visualize_leaves_out_yesterday_unless_all(self):
        self.log_session("Yesterday task", 1, 45)
        chart = os.path.join(self.home, "chart.png")
        out = self.run_cli("visualize", "--save", chart)
        self.assertIn("Nothing to chart for today", out)
        self.assertFalse(os.path.exists(chart))
        self.assertIn("Chart saved", self.run_cli("visualize", "--all", "--save", chart))
        self.assertTrue(os.path.exists(chart))


if __name__ == "__main__":
    unittest.main()
