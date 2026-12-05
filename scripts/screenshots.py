"""Regenerate the README images from real `timecard` runs.

Writes docs/dashboard.svg (the `timecard` dashboard), docs/terminal.svg
(a terminal session) and docs/chart.png (the `visualize` chart). Uses a
throwaway TIMECARD_HOME seeded with sample data, so your own ~/.timecard
is never read or changed.

    make screenshots
"""

import asyncio
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

SAMPLE_DAY = [
    ("Deep work: thesis draft", "09:00", "10:50"),
    ("Email", "10:55", "11:20"),
    ("Code review", "11:30", "12:15"),
    ("Deep work: thesis draft", "13:00", "14:30"),
    ("Gym", "17:30", "18:30"),
    ("Code review", "15:00", "15:40"),
]

SESSION = [
    ["status"],
    ["start", "Write blog post"],
    ["pause"],
    ["status"],
    ["resume"],
    ["summary"],
]


def timecard_bin():
    found = shutil.which("timecard", path=str(Path(sys.executable).parent))
    if not found:
        sys.exit("timecard isn't installed in this Python; run `make screenshots`.")
    return found


def seed(home):
    day = datetime.date(2026, 3, 24)
    logs = []
    for task, start, end in SAMPLE_DAY:
        logs.append(
            {
                "task": task,
                "start": f"{day}T{start}:00",
                "end": f"{day}T{end}:00",
            }
        )
    (Path(home) / "logs.json").write_text(json.dumps(logs, indent=2))


# (days ago, task, start, end) for the dashboard's week of history.
SAMPLE_WEEK = [
    (6, "Deep work: thesis", "09:00", "11:40"), (6, "Email", "12:00", "12:30"),
    (5, "Deep work: thesis", "09:30", "10:45"), (5, "Code review", "14:00", "15:10"),
    (4, "Gym", "07:00", "08:00"), (4, "Deep work: thesis", "10:00", "13:20"),
    (3, "Email", "09:00", "09:25"),
    (2, "Deep work: thesis", "08:30", "12:00"), (2, "Code review", "13:00", "14:30"), (2, "Gym", "18:00", "19:00"),
    (1, "Reading", "20:00", "21:15"), (1, "Deep work: thesis", "09:00", "10:30"),
    (0, "Email", "08:40", "09:05"), (0, "Deep work: thesis", "09:10", "11:25"), (0, "Code review", "11:35", "12:20"),
]


def dashboard_svg(home):
    os.environ["TIMECARD_HOME"] = home
    from timecard.app import TimeCardApp

    today = datetime.date.today()
    logs = []
    for ago, task, start, end in SAMPLE_WEEK:
        day = today - datetime.timedelta(days=ago)
        logs.append({"task": task, "start": f"{day}T{start}:00", "end": f"{day}T{end}:00"})
    (Path(home) / "logs.json").write_text(json.dumps(logs, indent=2))
    running_since = datetime.datetime.now() - datetime.timedelta(minutes=47, seconds=12)
    (Path(home) / "current_task.json").write_text(
        json.dumps({"task": "Write blog post", "start": running_since.isoformat()})
    )

    async def shoot():
        app = TimeCardApp()
        async with app.run_test(size=(104, 26)) as pilot:
            await pilot.pause(0.5)
            return app.export_screenshot(title="timecard")

    return asyncio.run(shoot())


def run(cmd, env):
    result = subprocess.run(
        [timecard_bin(), *cmd], env=env, capture_output=True, text=True, check=True
    )
    return result.stdout.rstrip("\n")


def terminal_svg(lines):
    font, line_h, pad, bar = 14, 20, 18, 32
    width = 760
    height = bar + pad * 2 + line_h * len(lines)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="TimeCard terminal session">',
        f'<rect width="{width}" height="{height}" rx="10" fill="#1e1e24"/>',
        f'<rect width="{width}" height="{bar}" rx="10" fill="#2c2c34"/>',
        f'<rect y="{bar - 10}" width="{width}" height="10" fill="#2c2c34"/>',
        '<circle cx="20" cy="16" r="6" fill="#ff5f57"/>',
        '<circle cx="40" cy="16" r="6" fill="#febc2e"/>',
        '<circle cx="60" cy="16" r="6" fill="#28c840"/>',
        f'<text x="{width / 2}" y="21" fill="#9a9aa5" font-size="13" text-anchor="middle" '
        'font-family="ui-monospace, SFMono-Regular, Menlo, monospace">timecard</text>',
        f'<g font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" '
        f'font-size="{font}" xml:space="preserve">',
    ]
    y = bar + pad + font
    for kind, text in lines:
        if kind == "cmd":
            out.append(
                f'<text x="{pad}" y="{y}"><tspan fill="#7ee787">$ </tspan>'
                f'<tspan fill="#f0f0f5">{escape(text)}</tspan></text>'
            )
        else:
            out.append(f'<text x="{pad}" y="{y}" fill="#b8b8c4">{escape(text)}</text>')
        y += line_h
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


def main():
    DOCS.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as home:
        (DOCS / "dashboard.svg").write_text(dashboard_svg(home))

    with tempfile.TemporaryDirectory() as home:
        seed(home)
        env = {**os.environ, "TIMECARD_HOME": home}

        lines = []
        for cmd in SESSION:
            lines.append(("cmd", "timecard " + " ".join(f'"{c}"' if " " in c else c for c in cmd)))
            for line in run(cmd, env).splitlines():
                if line.strip():
                    lines.append(("out", line))
        (DOCS / "terminal.svg").write_text(terminal_svg(lines))

        # Leave the demo task out of the chart so it shows the sample day.
        run(["stop"], env)
        seed(home)
        run(["visualize", "--save", str(DOCS / "chart.png")], env)

    print("Wrote docs/dashboard.svg, docs/terminal.svg and docs/chart.png")


if __name__ == "__main__":
    main()
