"""Glue between the browser terminal and the real timecard package.

Runs inside Pyodide. `run(line)` runs one shell line and returns what the
real CLI printed; `Dashboard` drives the real Textual app headless and
returns each frame as ANSI text for xterm.js to draw.
"""

import builtins
import contextlib
import io
import json
import os
import shlex
import sys

# timecard reads TIMECARD_HOME when a command runs, not on import, so
# these can come before the environment is set up below.
from timecard.cli import main as timecard_main
from timecard.logger import Logger
from timecard.sample import sample_logs

HOME = "/home/pyodide"
DATA = HOME + "/.timecard"
CHART = "/tmp/timecard-chart.png"

os.environ["TIMECARD_HOME"] = DATA
os.makedirs(DATA, exist_ok=True)
os.chdir(HOME)

HELP = """\
This is a sandbox running the real TimeCard CLI in your browser.

  timecard                       open the live dashboard (q to leave)
  timecard start "Task"          start timing a task
  timecard pause | resume        take a break, then pick it back up
  timecard status                what's running
  timecard stop                  stop and save
  timecard summary               time per task today
  timecard summary --week        the last 7 days (or --all)
  timecard visualize             chart of today (or --week, --all)
  timecard export --format csv   write export.csv (then: cat export.csv)
  timecard --help                every option

  demo     load a sample week of data
  ls       list files    cat FILE   show a file
  clear    clear the screen

Your data stays in this browser tab's storage.
Install for real:  pipx install git+https://github.com/bennytobby/TimeCard.git
"""


def load_demo():
    """Add the sample week to the saved sessions. Never drops a session the
    visitor logged, and running it twice adds nothing new."""
    logger = Logger()
    saved = logger.load_logs()
    have = {(log.get("task"), log.get("start"), log.get("end")) for log in saved}
    new = [log for log in sample_logs() if (log["task"], log["start"], log["end"]) not in have]
    if not new:
        return "The sample week is already loaded. Try: timecard summary --week\n"
    logger.save_logs(sorted(saved + new, key=lambda log: str(log.get("start"))))
    kept = f" next to your {len(saved)} saved" if saved else ""
    return f"Loaded a sample week ({len(new)} sessions){kept}. Try: timecard summary, or just timecard\n"


def _sandbox_input(prompt=""):
    print(prompt + "yes   (sandbox: answered for you)")
    return "yes"


def run(line):
    """Run one shell line. Returns (output, action) where action is "" or
    one of "clear", "dashboard", "chart"."""
    try:
        argv = shlex.split(line)
    except ValueError as err:
        return f"sh: {err}\n", ""
    if not argv:
        return "", ""

    cmd, args = argv[0], argv[1:]
    if cmd == "help":
        return HELP, ""
    if cmd == "clear":
        return "", "clear"
    if cmd == "demo":
        return load_demo(), ""
    if cmd == "ls":
        names = sorted(n for n in os.listdir(".") if not n.startswith("."))
        return ("  ".join(names) or "(no files yet; try timecard export --format csv)") + "\n", ""
    if cmd == "cat":
        if not args:
            return "cat: name a file, e.g. cat export.csv\n", ""
        try:
            with open(args[0]) as f:
                return f.read() + ("" if not args else "\n"), ""
        except OSError as err:
            return f"cat: {args[0]}: {err.strerror}\n", ""
    if cmd != "timecard":
        return f"{cmd}: command not found. This sandbox runs timecard; type help.\n", ""

    if not args or args == ["ui"]:
        return "", "dashboard"

    action = ""
    if args[0] == "visualize":
        # Keep --week / --all, but always save to the file the page shows.
        args = ["visualize", *(a for a in args[1:] if a in ("--week", "--all")), "--save", CHART]
        action = "chart"
        if os.path.exists(CHART):
            os.remove(CHART)

    out = io.StringIO()
    real_input = builtins.input
    builtins.input = _sandbox_input
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                timecard_main(args)
            except SystemExit:
                pass
    finally:
        builtins.input = real_input
    if action == "chart" and not os.path.exists(CHART):
        action = ""
    return out.getvalue(), action


def chart_bytes():
    with open(CHART, "rb") as f:
        return f.read()


def snapshot():
    """Every data file, for saving to the browser's storage."""
    files = {}
    for name in os.listdir(DATA):
        with open(os.path.join(DATA, name)) as f:
            files[name] = f.read()
    return json.dumps(files)


def restore(blob):
    try:
        files = json.loads(blob)
    except ValueError:
        return
    for name, text in files.items():
        if "/" in name or name.startswith("."):
            continue
        with open(os.path.join(DATA, name), "w") as f:
            f.write(text)


class Dashboard:
    """The real TimeCardApp, run headless, drawn as ANSI frames."""

    async def open(self, cols, rows):
        from timecard.app import TimeCardApp

        self.app = TimeCardApp()
        self._ctx = self.app.run_test(size=(cols, rows))
        self.pilot = await self._ctx.__aenter__()
        await self.pilot.pause(0.1)

    @property
    def running(self):
        # App.exit() (the q key) sets a return code.
        return self.app.return_code is None

    async def press(self, key):
        await self.pilot.press(key)
        await self.pilot.pause(0.02)

    async def resize(self, cols, rows):
        await self.pilot.resize_terminal(cols, rows)
        await self.pilot.pause(0.05)

    async def close(self):
        try:
            await self._ctx.__aexit__(None, None, None)
        except Exception:
            pass

    def frame(self):
        from rich.console import Console

        width, height = self.app.size
        console = Console(
            width=width,
            height=height,
            file=io.StringIO(),
            force_terminal=True,
            color_system="truecolor",
            legacy_windows=False,
            safe_box=False,
        )
        # Same render path as App.export_screenshot, but kept as ANSI text.
        screen = self.app.screen._compositor.render_update(
            full=True, screen_stack=self.app._background_screens, simplify=False
        )
        console.print(screen, end="")
        return console.file.getvalue()
