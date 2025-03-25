import matplotlib.pyplot as plt
from logger import Logger
import datetime

class Visualizer:
    def __init__(self):
        self.logger = Logger()

    def plot_summary(self):
        logs = self.logger.load_logs()
        now = datetime.datetime.now()
        summary = {}

        for log in logs:
            start = datetime.datetime.fromisoformat(log["start"])
            end = datetime.datetime.fromisoformat(log["end"])

            task = log["task"]
            duration = (end - start).total_seconds() / 60
            summary[task] = summary.get(task, 0) + duration

        if not summary:
            print(f"No data to visualize.")
            return

        tasks = list(summary.keys())
        minutes = list(summary.values())

        plt.figure(figsize=(10, 5))
        plt.bar(tasks, minutes, color="skyblue")
        plt.xlabel("Tasks")
        plt.ylabel("Time Spent (minutes)")
        plt.title(f"Time Summary (day)")
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.show()
