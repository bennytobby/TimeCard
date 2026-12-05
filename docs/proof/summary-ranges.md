# Proof: summary and visualize ranges

What was run for this change on 2026-12-04, and what it showed. "Before" means
the code on the parent branch (`nova/01e01701-dashboard-sandbox`, PR #2) with
this branch's tests.

## The new summary tests fail before the fix

`tracker.py`, `visualizer.py`, `cli.py` and `stats.py` from the parent branch,
`tests/test_timecard.py` from this branch:

```
FAIL: test_summary_shows_only_today_by_default
AssertionError: 'Time summary: today' not found in '\n Time Summary (day):\n• Today task: 90.0 minutes\n• Yesterday task: 45.0 minutes\n'
FAIL: test_summary_with_nothing_today_points_to_wider_ranges
AssertionError: 'Nothing logged today' not found in '\n Time Summary (day):\n• Yesterday task: 45.0 minutes\n'
FAIL: test_visualize_leaves_out_yesterday_unless_all
AssertionError: 'Nothing to chart for today' not found in 'Chart saved to …/chart.png\n'
ERROR: test_summary_all_includes_yesterday      (argparse exits: no --all option)
ERROR: test_summary_week_covers_the_last_7_days (argparse exits: no --week option)
Ran 16 tests
FAILED (failures=3, errors=2)
```

The first failure is the bug itself: the "day" summary listed yesterday's 45
minutes.

## The new sandbox tests fail before the fix

`web/src/runtime.py` and `web/src/main.js` from before the fix:

```
desktop: demo keeps saved sessions
  Expected substring: "next to your 1 saved"
  Received: "... ~ $ demo Loaded a sample week (15 sessions). ..."   (saved session overwritten)
desktop: an empty chart request clears the old chart
  expect(locator).toBeHidden() failed  Received: visible
2 failed
```

## After the fix

| Command | Result |
| --- | --- |
| `make check` | `Ran 27 tests … OK`, then the CLI smoke run prints `Time summary: today` |
| `make screenshots` | `Wrote docs/dashboard.svg, docs/terminal.svg and docs/chart.png` |
| `cd web && PORT=4391 npx playwright test` | `4 passed`, none skipped |
| `GET /%E0%A4%A` on `web/serve.mjs` | `400`, and the next `GET /` is `200` |

Port 4391 because another program on this Mac already listens on Playwright's
default 4317.
