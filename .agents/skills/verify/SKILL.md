---
name: verify
description: Install TimeCard the way a user does and drive a real start/pause/resume/stop/summary/chart session before saying a change is done.
---

# Verify TimeCard

TimeCard is a CLI, so "boot the app" means installing it as a command and running it.

## Boot

From a fresh worktree, no network services needed (pip needs PyPI once for matplotlib):

```bash
make check
```

That makes `.venv`, installs TimeCard into it in editable mode, runs `tests/` and a short CLI session.

## One real flow

Always use a throwaway data folder so `~/.timecard` is never touched:

```bash
export TIMECARD_HOME=$(mktemp -d)
.venv/bin/timecard start "Verify"
.venv/bin/timecard pause && .venv/bin/timecard status     # "Paused task: Verify"
.venv/bin/timecard resume && .venv/bin/timecard status    # "Currently tracking: Verify"
.venv/bin/timecard stop && .venv/bin/timecard summary     # "• Verify: … minutes"
.venv/bin/timecard visualize --save "$TIMECARD_HOME/chart.png"
```

Each command is a separate process, so this is what proves state survives between commands. Open the saved chart and look at it.

If the change touches what the README shows, run `make screenshots` and open `docs/terminal.svg` (render it with `qlmanage -t -s 900 -o <dir> docs/terminal.svg` on a Mac) and `docs/chart.png`.

## Install like a user

CI's `pipx` job does `pipx install .` and runs the same flow. To do it by hand: `python3 -m pip install --user pipx && pipx install .`.

## Limits

- `timecard visualize` without `--save` opens a window; agents can't see it, so use `--save`.
- `timecard reset` asks for confirmation on stdin: `echo yes | timecard reset`.

## If it won't run

- `ModuleNotFoundError: timecard`: run through `.venv/bin/…`, or re-run `make check` after `make clean`.
- "Matplotlib is building the font cache" on first run is normal and takes a few seconds.
