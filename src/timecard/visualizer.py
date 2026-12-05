import datetime

from timecard import stats
from timecard.logger import Logger

class Visualizer:
    def __init__(self):
        self.logger = Logger()

    def plot_summary(self, save_to=None, span="day"):
        """Bar chart of time per task for today, the last 7 days ("week") or "all"."""
        logs = self.logger.load_logs()
        today = datetime.date.today()
        title = stats.span_title(span, today)
        summary = stats.minutes_by_task(logs, today, days=stats.SPAN_DAYS[span])

        if not summary:
            hint = {"day": " Try --week or --all.", "week": " Try --all.", "all": ""}[span]
            print(f"Nothing to chart for {title}.{hint}")
            return

        if save_to:
            import matplotlib

            matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        tasks = list(summary.keys())
        minutes = list(summary.values())

        plt.figure(figsize=(10, 5))
        bars = plt.bar(tasks, minutes, color="skyblue")
        plt.bar_label(bars, labels=[stats.fmt_minutes(m) for m in minutes], padding=3)
        plt.margins(y=0.12)  # room for the label on the tallest bar
        plt.xlabel("Tasks")
        plt.ylabel("Time Spent (minutes)")
        plt.title(f"Time summary: {title}")
        plt.xticks(rotation=45)
        plt.tight_layout()
        if save_to:
            plt.savefig(save_to, dpi=150)
            print(f"Chart saved to {save_to}")
        else:
            plt.show()
