# TimeCard

[![CI](https://github.com/bennytobby/TimeCard/actions/workflows/ci.yml/badge.svg)](https://github.com/bennytobby/TimeCard/actions/workflows/ci.yml)

Track where your day goes without leaving the terminal. Type `timecard` and you get a live timer, one-key switching between tasks, and today's and this week's totals as they happen.

**Try it in your browser: [timecard-cli.vercel.app](https://timecard-cli.vercel.app).** It's the real code running on WebAssembly, so there's nothing to install.

![The TimeCard dashboard: a running timer for "Write blog post", recent tasks, today's time per task and the last 7 days as bars](docs/dashboard.svg)

## Install

TimeCard needs Python 3.10 or newer. The easiest way is [pipx](https://pipx.pypa.io), which gives it its own environment and puts `timecard` on your path:

```bash
pipx install git+https://github.com/bennytobby/TimeCard.git
```

To work on it instead:

```bash
git clone https://github.com/bennytobby/TimeCard.git
cd TimeCard
make check        # makes .venv, installs TimeCard into it, runs the tests
```

## The dashboard

Run `timecard` on its own (or `timecard ui`).

| Key | Does |
| --- | --- |
| `n` | Type a new task, then Enter to start it. If something is already running, it's saved first. |
| ↑ ↓ Enter | Switch to a recent task in one step. |
| `p` | Pause or resume. Paused time doesn't count. |
| `s` | Stop and save. |
| `q` | Quit. The timer keeps running; open `timecard` again later to see it. |

The dashboard and the commands below share the same files, so `timecard stop` in another terminal shows up on the dashboard within a second.

## Commands

For scripts, aliases and quick one-offs:

![A terminal session: start a task, pause, check status, resume, and print the day's summary](docs/terminal.svg)

```bash
timecard start "Write report"       # start timing a task
timecard pause                      # step away
timecard resume                     # pick it back up
timecard status                     # what's running, and for how long
timecard stop                       # stop and save the session
timecard summary                    # time per task today, e.g. "1h 30m"
timecard summary --week             # the last 7 days, with a total per day
timecard summary --all              # every session ever logged
timecard visualize                  # open a bar chart of today (also takes --week or --all)
timecard visualize --save day.png   # or save it as an image
timecard export --format csv        # write export.csv in this folder (or --format json)
timecard reset                      # delete every saved session (asks first)
```

`timecard visualize` draws the same totals with matplotlib. A session counts toward the day it started on.

![Bar chart of minutes spent per task](docs/chart.png)

## Where your data lives

Sessions are saved to `~/.timecard/logs.json`, so `timecard` sees the same history from any folder. Set `TIMECARD_HOME` to keep them somewhere else:

```bash
export TIMECARD_HOME=~/Dropbox/timecard
```

Each session is one entry:

```json
[
  {
    "task": "Fill Taxes",
    "start": "2025-03-24T10:00:00",
    "end": "2025-03-24T11:15:00"
  }
]
```

Upgrading from the old `python main.py` version? Copy the `logs.json` from the folder you used to run it into `~/.timecard/`.

## Development

- `make check` runs the unit tests and a real `timecard` session against a throwaway data folder. CI runs the same on Python 3.10, 3.12 and 3.15, plus a `pipx install` of the repo.
- `web/` is the browser sandbox: a static site that runs `src/timecard` unchanged in [Pyodide](https://pyodide.org) and deploys to Vercel from `main`. `cd web && npm ci && npx playwright test` builds it and drives it on desktop and phone widths.
- `make screenshots` regenerates the three images above from real `timecard` output, using a sample day rather than your own data.
