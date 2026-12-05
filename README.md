# TimeCard

[![CI](https://github.com/bennytobby/TimeCard/actions/workflows/ci.yml/badge.svg)](https://github.com/bennytobby/TimeCard/actions/workflows/ci.yml)

Track where your day goes from the terminal. Start a task, pause it, stop it, then see the totals as a list or a chart.

![A terminal session: start a task, pause, check status, resume, and print the day's summary](docs/terminal.svg)

![Bar chart of minutes spent per task](docs/chart.png)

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

## Use

```bash
timecard start "Write report"       # start timing a task
timecard pause                      # step away
timecard resume                     # pick it back up
timecard status                     # what's running, and for how long
timecard stop                       # stop and save the session
timecard summary                    # minutes per task
timecard visualize                  # open a bar chart
timecard visualize --save day.png   # or save it as an image
timecard export --format csv        # write export.csv in this folder (or --format json)
timecard reset                      # delete every saved session (asks first)
```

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
- `make screenshots` regenerates the two images above from real `timecard` output, using a sample day rather than your own data.
