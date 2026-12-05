import os
import json
import datetime
import csv
from timecard import stats
from timecard.logger import Logger
from timecard.paths import data_file

class TimeTracker:
    def __init__(self):
        self.logger = Logger()
        self.state_file = data_file("current_task.json")
        self.paused_file = data_file("paused_task.json")
        self.active_task, self.start_time = self._load_state()

    def _load_state(self):
        if os.path.exists(self.state_file):
            with open(self.state_file, "r") as f:
                data = json.load(f)
                return data["task"], datetime.datetime.fromisoformat(data["start"])
        return None, None

    def _save_state(self):
        with open(self.state_file, "w") as f:
            json.dump({
                "task": self.active_task,
                "start": self.start_time.isoformat()
            }, f)

    def _clear_state(self):
        if os.path.exists(self.state_file):
            os.remove(self.state_file)

    def start_task(self, task_name):
        if self.active_task:
            print(f"Already tracking: {self.active_task} (started at {self.start_time})")
            return
        self.active_task = task_name
        self.start_time = datetime.datetime.now()
        self._save_state()
        print(f"Started tracking '{task_name}' at {self.start_time.strftime('%H:%M:%S')}")

    def paused_task(self):
        """Name of the paused task, or None."""
        data = self._load_paused()
        return data.get("task") if data else None

    def _load_paused(self):
        if not os.path.exists(self.paused_file):
            return None
        try:
            with open(self.paused_file, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def stop_task(self):
        if not self.active_task:
            paused = self.paused_task()
            if paused:
                # Its time was already saved when it was paused.
                os.remove(self.paused_file)
                print(f"Stopped paused task '{paused}'.")
                return
            print("No task currently being tracked.")
            return
        end_time = datetime.datetime.now()
        self.logger.append_log(self.active_task, self.start_time, end_time)
        print(f"Stopped tracking '{self.active_task}'. Duration: {end_time - self.start_time}")
        self._clear_state()
        self.active_task = None
        self.start_time = None

        if os.path.exists(self.paused_file):
            try:
                with open(self.paused_file, "r") as f:
                    paused_data = json.load(f)
                    if paused_data.get("task") == self.active_task:
                        os.remove(self.paused_file)
            except Exception:
                pass


    def get_summary(self, span="day"):
        """Print time per task for today, the last 7 days ("week") or "all"."""
        logs = self.logger.load_logs()
        today = datetime.date.today()
        totals = stats.minutes_by_task(logs, today, days=stats.SPAN_DAYS[span])

        print(f"Time summary: {stats.span_title(span, today)}")
        if not totals:
            hint = {
                "day": "Nothing logged today. Try: timecard summary --week (or --all)",
                "week": "Nothing logged in the last 7 days. Try: timecard summary --all",
                "all": 'Nothing logged yet. Start with: timecard start "Task"',
            }[span]
            print(f"  {hint}")
            return

        # Wide enough for every task name and a "Sat 28 Nov" day label.
        width = max([len(task) for task in totals] + [10]) + 2
        for task, minutes in totals.items():
            print(f"  {task:<{width}}{stats.fmt_minutes(minutes):>7}")
        print(f"  {'Total':<{width}}{stats.fmt_minutes(sum(totals.values())):>7}")

        if span == "week":
            print("\nBy day:")
            for day, minutes in stats.minutes_by_day(logs, today, 7):
                print(f"  {stats.fmt_date(day):<{width}}{stats.fmt_minutes(minutes) if minutes else '·':>7}")

    def pause_task(self):
        if not self.active_task:
            print("No task is currently active to pause.")
            return

        # Save the time worked so far as its own session, so the pause
        # itself is never counted.
        now = datetime.datetime.now()
        self.logger.append_log(self.active_task, self.start_time, now)
        pause_data = {
            "task": self.active_task,
            "paused_at": now.isoformat()
        }

        with open(self.paused_file, "w") as f:
            json.dump(pause_data, f)

        self._clear_state()
        print(f"Paused task '{self.active_task}' at {now.strftime('%H:%M:%S')}")
        self.active_task = None
        self.start_time = None

    def resume_task(self):
        if self.active_task:
            print(f"Already tracking '{self.active_task}'. Stop it before resuming another.")
            return

        if not os.path.exists(self.paused_file):
            print("No paused task to resume.")
            return

        try:
            with open(self.paused_file, "r") as f:
                pause_data = json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            print("Paused task file is invalid or unreadable.")
            return

        self.active_task = pause_data.get("task")
        if "paused_at" in pause_data:
            self.start_time = datetime.datetime.now()
        else:
            # Paused by an older TimeCard, which saved nothing at pause time.
            self.start_time = datetime.datetime.fromisoformat(pause_data.get("start_time"))

        print(f"Resumed task '{self.active_task}' at {datetime.datetime.now().strftime('%H:%M:%S')}")

        os.remove(self.paused_file)
        self._save_state()

    def get_status(self):
        if self.active_task:
            elapsed = datetime.datetime.now() - self.start_time
            print(f"Currently tracking: {self.active_task} (elapsed: {elapsed})")
        elif os.path.exists(self.paused_file):
            try:
                with open(self.paused_file, "r") as f:
                    paused_data = json.load(f)
                    task = paused_data.get("task")
                    paused_at = datetime.datetime.fromisoformat(
                        paused_data.get("paused_at") or paused_data.get("start_time")
                    )
                    print(f"Paused task: {task} (paused at {paused_at.strftime('%H:%M:%S')})")
            except Exception:
                print("A task appears to be paused, but the data is unreadable.")
        else:
            print("No task is currently being tracked or paused.")

    def reset_logs(self):
        confirm = input("Are you sure you want to delete all logs? This action cannot be undone. (yes/no): ")
        if confirm.lower() == "yes":
            self.logger.save_logs([])
            if os.path.exists(self.paused_file):
                os.remove(self.paused_file)
            print("All logs and paused task have been cleared.")
        else:
            print("Reset canceled.")

    def export_logs(self, file_format):
        logs = self.logger.load_logs()
        if not logs:
            print("No logs to export.")
            return

        if file_format == "json":
            with open("export.json", "w") as f:
                json.dump(logs, f, indent=2)
            print("Logs exported to export.json")

        elif file_format == "csv":
            with open("export.csv", "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Task", "Start Time", "End Time", "Duration (minutes)"])
                for log in logs:
                    start = datetime.datetime.fromisoformat(log["start"])
                    end = datetime.datetime.fromisoformat(log["end"])
                    duration = (end - start).total_seconds() / 60
                    writer.writerow([log["task"], log["start"], log["end"], round(duration, 2)])
            print("Logs exported to export.csv")
