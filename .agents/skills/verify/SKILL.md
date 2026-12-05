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
.venv/bin/timecard stop && .venv/bin/timecard summary     # "Verify   0m" under "Time summary: today"
.venv/bin/timecard visualize --save "$TIMECARD_HOME/chart.png"
```

Each command is a separate process, so this is what proves state survives between commands. Open the saved chart and look at it.

## The dashboard

`timecard` with no arguments opens a Textual dashboard, which needs a real terminal. Agents drive it headless instead:

- `tests/test_app.py` presses keys through Textual's `run_test` pilot (type a task, `p`, `p`, `s`, pick a recent task) and checks the files on disk. It runs in `make check`.
- To look at it, run `make screenshots` and render `docs/dashboard.svg` with `qlmanage -t -s 1400 -o <dir> docs/dashboard.svg` (on a Mac), then open the PNG. Also check a small terminal: run the app with `run_test(size=(80, 24))` and `app.export_screenshot()`. All 7 days of the week panel and the input placeholder must fit.

## The browser sandbox (`web/`)

A static site that runs `src/timecard` unchanged in Pyodide and draws the dashboard in xterm.js:

```bash
cd web && NODE_ENV=development npm ci --include=dev
npx playwright test --reporter=line   # builds, serves with vercel.json's headers, drives desktop + phone
```

Open `web/test-results/verify/*.png` (desktop dashboard, desktop chart, phone) and look at them. The test fails on any console error, so a CSP that blocks Pyodide shows up here. It needs network access (Pyodide from cdn.jsdelivr.net, Textual from PyPI). When the page changes, copy `test-results/verify/og.png` to `web/src/og.png`.

Locally Playwright reuses whatever already listens on port 4317. If every test fails at "Ready." and the page says "Forbidden", something else has that port: run `PORT=4391 npx playwright test` instead.

Playwright's `waitForFunction` is blocked by the site's CSP; use locator assertions. To click around by hand: `node build.mjs && node serve.mjs`, then open http://127.0.0.1:4317.

If the change touches what the README shows, run `make screenshots` and open all three images in `docs/`.

## Install like a user

CI's `pipx` job does `pipx install .` and runs the same flow. To do it by hand: `python3 -m pip install --user pipx && pipx install .`.

## Limits

- `timecard visualize` without `--save` opens a window; agents can't see it, so use `--save`.
- Agents can't type into a real interactive dashboard; the pilot tests and screenshots stand in for that. Say so in the PR.
- `timecard reset` asks for confirmation on stdin: `echo yes | timecard reset`.

## If it won't run

- `ModuleNotFoundError: timecard`: run through `.venv/bin/…`, or re-run `make check` after `make clean`.
- "Matplotlib is building the font cache" on first run is normal and takes a few seconds.
