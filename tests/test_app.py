import asyncio
import datetime
import json
import os
import tempfile
import unittest

from textual.widgets import Digits, Label, Static

from timecard.app import TimeCardApp
from timecard.logger import Logger
from timecard.tracker import TimeTracker


class DashboardTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._old_home = os.environ.get("TIMECARD_HOME")
        os.environ["TIMECARD_HOME"] = self._tmp.name

    def tearDown(self):
        if self._old_home is None:
            os.environ.pop("TIMECARD_HOME", None)
        else:
            os.environ["TIMECARD_HOME"] = self._old_home
        self._tmp.cleanup()

    def text(self, app, selector, kind=Label):
        return str(app.query_one(selector, kind).render())

    async def wait_until(self, pilot, check, timeout=5):
        """Let the app run until `check()` is true; fail after `timeout` seconds."""
        deadline = asyncio.get_running_loop().time() + timeout
        while not check():
            if asyncio.get_running_loop().time() > deadline:
                self.fail(f"Dashboard didn't reach the expected state within {timeout}s")
            await pilot.pause(0.05)

    async def test_type_a_task_pause_resume_and_stop(self):
        app = TimeCardApp()
        async with app.run_test(size=(110, 34)) as pilot:
            self.assertIn("IDLE", self.text(app, "#state"))

            # No history yet, so the new-task box has focus.
            await pilot.press(*"Write report", "enter")
            await pilot.pause()
            self.assertEqual(TimeTracker().active_task, "Write report")
            self.assertIn("TRACKING", self.text(app, "#state"))
            self.assertIn("Write report", self.text(app, "#today", Static))

            await pilot.press("p")
            await pilot.pause()
            self.assertEqual(TimeTracker().paused_task(), "Write report")
            self.assertIn("PAUSED", self.text(app, "#state"))

            await pilot.press("p")
            await pilot.pause()
            self.assertEqual(TimeTracker().active_task, "Write report")

            await pilot.press("s")
            await pilot.pause()
            tracker = TimeTracker()
            self.assertIsNone(tracker.active_task)
            self.assertIsNone(tracker.paused_task())
            # One session before the pause, one after.
            self.assertEqual([l["task"] for l in Logger().load_logs()], ["Write report", "Write report"])

    async def test_picking_a_recent_task_switches_to_it(self):
        start = datetime.datetime.now().replace(microsecond=0) - datetime.timedelta(hours=2)
        Logger().append_log("Email", start, start + datetime.timedelta(minutes=20))
        Logger().append_log("Deep work", start + datetime.timedelta(minutes=30), start + datetime.timedelta(minutes=90))
        TimeTracker().start_task("Reading")

        app = TimeCardApp()
        async with app.run_test(size=(110, 34)) as pilot:
            # Recent list has focus: Reading (running), Deep work, Email.
            await pilot.press("down", "enter")
            await pilot.pause()
            self.assertEqual(TimeTracker().active_task, "Deep work")
            # Switching saved the Reading session.
            self.assertEqual(Logger().load_logs()[-1]["task"], "Reading")
            self.assertIn("Deep work", self.text(app, "#task"))

    async def test_picks_up_changes_made_from_the_cli(self):
        app = TimeCardApp()
        async with app.run_test(size=(110, 34)) as pilot:
            TimeTracker().start_task("From another terminal")
            # The dashboard re-reads the files once a second.
            await self.wait_until(pilot, lambda: "From another terminal" in self.text(app, "#task"))
            self.assertRegex(str(app.query_one("#clock", Digits).value), r"^00:00:0\d$")

    async def test_old_style_paused_file_still_resumes(self):
        start = datetime.datetime.now() - datetime.timedelta(minutes=5)
        with open(os.path.join(self._tmp.name, "paused_task.json"), "w") as f:
            json.dump({"task": "Old pause", "start_time": start.isoformat()}, f)
        app = TimeCardApp()
        async with app.run_test(size=(110, 34)) as pilot:
            self.assertIn("PAUSED", self.text(app, "#state"))
            await pilot.press("p")
            await pilot.pause()
            self.assertEqual(TimeTracker().active_task, "Old pause")


if __name__ == "__main__":
    unittest.main()
