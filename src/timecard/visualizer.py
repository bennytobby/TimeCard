import datetime

from timecard.logger import Logger

class Visualizer:
    def __init__(self):
        self.logger = Logger()

    def plot_summary(self, save_to=None):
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

        if save_to:
            import matplotlib

            matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        tasks = list(summary.keys())
        minutes = list(summary.values())

        plt.figure(figsize=(10, 5))
        plt.bar(tasks, minutes, color="skyblue")
        plt.xlabel("Tasks")
        plt.ylabel("Time Spent (minutes)")
        plt.title(f"Time Summary (day)")
        plt.xticks(rotation=45)
        plt.tight_layout()
        if save_to:
            plt.savefig(save_to, dpi=150)
            print(f"Chart saved to {save_to}")
        else:
            plt.show()
