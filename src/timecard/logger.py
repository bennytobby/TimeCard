import json
import os
from datetime import datetime

from timecard.paths import data_file

class Logger:
    def __init__(self, filename=None):
        self.filename = filename or data_file("logs.json")
        if not os.path.exists(self.filename):
            with open(self.filename, "w") as f:
                json.dump([], f)

    def load_logs(self):
        try:
            with open(self.filename, "r") as f:
                content = f.read().strip()
                return json.loads(content) if content else []
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def save_logs(self, logs):
        with open(self.filename, "w") as f:
            json.dump(logs, f, indent=2)

    def append_log(self, task, start, end):
        logs = self.load_logs()
        logs.append({
            "task": task,
            "start": start.isoformat(),
            "end": end.isoformat()
        })
        self.save_logs(logs)

    def export_logs(self, format="csv", output_file=None):
        logs = self.load_logs()
        if format == "csv":
            output_file = output_file or "export.csv"
            import csv
            with open(output_file, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["task", "start", "end"])
                writer.writeheader()
                writer.writerows(logs)
            print(f"Logs exported to {output_file}")
        elif format == "json":
            output_file = output_file or "export.json"
            with open(output_file, "w") as f:
                json.dump(logs, f, indent=2)
            print(f"Logs exported to {output_file}")
        else:
            print("Unsupported format. Use 'csv' or 'json'.")
