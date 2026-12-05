"""The `timecard` dashboard: a live timer plus today's and this week's totals.

It reads and writes the same files as the subcommands, so `timecard stop`
in another terminal shows up here within a second, and the other way round.
"""

import contextlib
import datetime
import io

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Digits, Footer, Input, Label, OptionList, Static

from timecard import stats
from timecard.tracker import TimeTracker

BAR_WIDTH = 22


def bar(text, value, biggest, width, style):
    """Append a bar to `text`: the filled part in `style`, the rest dim."""
    filled = 0 if biggest <= 0 else max(1 if value > 0 else 0, round(width * value / biggest))
    text.append("█" * filled, style=style)
    text.append("─" * (width - filled), style="bright_black")


def bar_width(widget, other_columns):
    # content width minus the label and number columns; BAR_WIDTH before layout
    available = widget.content_size.width - other_columns
    return max(6, available) if widget.content_size.width else BAR_WIDTH


def fmt_elapsed(delta):
    seconds = max(0, int(delta.total_seconds()))
    hours, rest = divmod(seconds, 3600)
    return f"{hours:02d}:{rest // 60:02d}:{rest % 60:02d}"


class TimeCardApp(App):
    TITLE = "TimeCard"
    CSS = """
    Screen { padding: 1 2 0 2; }
    #top { height: 11; }
    #bottom { height: 1fr; margin: 1 0; }
    .panel {
        border: round $panel-lighten-2;
        border-title-color: $text-muted;
        padding: 0 1;
    }
    #timer { width: 2fr; }
    #recent-panel { width: 1fr; margin-left: 1; border-subtitle-color: $text-muted; }
    #today, #week { width: 1fr; height: 100%; }
    #week { margin-left: 1; }
    #state { color: $text-muted; text-style: bold; }
    #task { text-style: bold; height: 1; }
    #clock { width: auto; color: $text-muted; }
    #timer.running { border: round $success; }
    #timer.running #clock { color: $success; }
    #timer.running #state { color: $success; }
    #timer.paused { border: round $warning; }
    #timer.paused #clock { color: $warning; }
    #timer.paused #state { color: $warning; }
    #new { margin-top: 1; }
    #recent { border: none; height: 1fr; padding: 0; background: transparent; }
    """

    BINDINGS = [
        Binding("n", "new_task", "New task"),
        Binding("p", "pause_resume", "Pause/resume"),
        Binding("s", "stop", "Stop"),
        Binding("escape", "leave_input", "Back", show=False),
        Binding("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        with Horizontal(id="top"):
            with Vertical(id="timer", classes="panel"):
                yield Label("", id="state")
                yield Label("", id="task")
                yield Digits("00:00:00", id="clock")
                yield Input(placeholder="New task, then Enter", id="new")
            with Vertical(id="recent-panel", classes="panel"):
                yield OptionList(id="recent")
        with Horizontal(id="bottom"):
            yield Static(id="today", classes="panel")
            yield Static(id="week", classes="panel")
        yield Footer()

    def on_mount(self):
        self.query_one("#timer").border_title = "Now"
        self.query_one("#recent-panel").border_title = "Recent"
        self.query_one("#recent-panel").border_subtitle = "Enter to switch"
        self._recent = []
        self.refresh_all()
        self.set_interval(1, self.refresh_all)
        # Bars size themselves to their panel, which only has a size after layout.
        self.call_after_refresh(self.refresh_all)
        if self._recent:
            self.query_one("#recent", OptionList).focus()
        else:
            self.query_one("#new", Input).focus()

    def on_resize(self):
        self.call_after_refresh(self.refresh_all)

    # Data

    def tracker(self):
        # Re-read from disk every time so changes from the CLI show up.
        return TimeTracker()

    def run_quietly(self, fn, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            fn(*args)
        self.refresh_all()

    def refresh_all(self):
        tracker = self.tracker()
        now = datetime.datetime.now()
        logs = tracker.logger.load_logs()
        running = (tracker.active_task, tracker.start_time) if tracker.active_task else None
        paused = None if running else tracker.paused_task()

        timer = self.query_one("#timer")
        timer.set_class(bool(running), "running")
        timer.set_class(bool(paused), "paused")
        if running:
            self.query_one("#state", Label).update("● TRACKING")
            self.query_one("#task", Label).update(running[0])
            self.query_one("#clock", Digits).update(fmt_elapsed(now - running[1]))
        elif paused:
            self.query_one("#state", Label).update("❚❚ PAUSED · p to resume")
            self.query_one("#task", Label).update(paused)
            done = stats.minutes_by_task(logs, now.date()).get(paused, 0)
            self.query_one("#clock", Digits).update(fmt_elapsed(datetime.timedelta(minutes=done)))
        else:
            self.query_one("#state", Label).update("IDLE")
            self.query_one("#task", Label).update("Pick a recent task or type a new one")
            self.query_one("#clock", Digits).update("00:00:00")

        self.render_today(logs, running, now)
        self.render_week(logs, running, now)
        self.render_recent(logs, running[0] if running else paused)

    def render_today(self, logs, running, now):
        totals = stats.minutes_by_task(logs, now.date(), running, now)
        panel = self.query_one("#today", Static)
        panel.border_title = f"Today · {stats.fmt_minutes(sum(totals.values()))}"
        text = Text()
        if not totals:
            text.append("Nothing tracked yet today.", style="dim")
        else:
            biggest = max(totals.values())
            width = bar_width(panel, 18 + 1 + 8)
            for task, minutes in list(totals.items())[:8]:
                is_running = running and task == running[0]
                text.append(f"{task[:18]:<18} ", style="bold" if is_running else "")
                bar(text, minutes, biggest, width, "green" if is_running else "cyan")
                text.append(f" {stats.fmt_minutes(minutes):>7}\n")
        text.rstrip()
        panel.update(text)

    def render_week(self, logs, running, now):
        days = stats.minutes_by_day(logs, now.date(), 7, running, now)
        biggest = max(m for _d, m in days)
        week_total = sum(m for _d, m in days)
        panel = self.query_one("#week", Static)
        panel.border_title = f"Last 7 days · {stats.fmt_minutes(week_total)}"
        text = Text()
        width = bar_width(panel, 8 + 8)
        for day, minutes in days:
            today = day == now.date()
            text.append(f"{day:%a %d}  ", style="bold" if today else "dim")
            bar(text, minutes, biggest, width, "magenta" if today else "blue")
            text.append(f" {stats.fmt_minutes(minutes) if minutes else '·':>7}\n")
        text.rstrip()
        panel.update(text)

    def render_recent(self, logs, current):
        recent = stats.recent_tasks(logs)
        if current and current not in recent:
            recent.insert(0, current)
        if recent == self._recent:
            return
        self._recent = recent
        options = self.query_one("#recent", OptionList)
        highlighted = options.highlighted
        options.clear_options()
        options.add_options(recent)
        if recent:
            options.highlighted = min(highlighted or 0, len(recent) - 1)

    # Actions

    def start(self, task):
        task = task.strip()
        if not task:
            return
        tracker = self.tracker()
        if tracker.active_task == task:
            return
        if tracker.active_task or tracker.paused_task():
            self.run_quietly(tracker.stop_task)
            tracker = self.tracker()
        self.run_quietly(tracker.start_task, task)
        self.notify(f"Tracking {task}", timeout=2)

    def on_input_submitted(self, event: Input.Submitted):
        self.start(event.value)
        event.input.value = ""
        self.query_one("#recent", OptionList).focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected):
        self.start(str(event.option.prompt))

    def action_new_task(self):
        self.query_one("#new", Input).focus()

    def action_leave_input(self):
        self.query_one("#recent", OptionList).focus()

    def action_pause_resume(self):
        tracker = self.tracker()
        if tracker.active_task:
            self.run_quietly(tracker.pause_task)
        elif tracker.paused_task():
            self.run_quietly(tracker.resume_task)

    def action_stop(self):
        tracker = self.tracker()
        name = tracker.active_task or tracker.paused_task()
        if name:
            self.run_quietly(tracker.stop_task)
            self.notify(f"Saved {name}", timeout=2)


def run():
    TimeCardApp().run()
