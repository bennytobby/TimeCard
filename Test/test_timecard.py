import os
import unittest
import json
import datetime
from tracker import TimeTracker
from logger import Logger

class TimeCardTest(unittest.TestCase):
    def setUp(self):
        self.test_log_file = "test_logs.json"
        self.test_paused_file = "test_paused.json"
        self.logger = Logger(filename=self.test_log_file)
        self.tracker = TimeTracker()
        self.tracker.logger = self.logger
        self.tracker.paused_file = self.test_paused_file

        for file in [self.test_log_file, self.test_paused_file]:
            if os.path.exists(file):
                os.remove(file)

    def tearDown(self):
        # Clean up test files after each test
        if os.path.exists(self.test_log_file):
            os.remove(self.test_log_file)
        if os.path.exists(self.test_paused_file):
            os.remove(self.test_paused_file)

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
