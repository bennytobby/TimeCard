"""Totals over saved sessions, for the dashboard.

A session counts toward the day it started on. The task running right now
can be passed in as `running` so totals tick up live.
"""

import datetime


def _sessions(logs, running=None, now=None):
    for log in logs:
        try:
            start = datetime.datetime.fromisoformat(log["start"])
            end = datetime.datetime.fromisoformat(log["end"])
        except (KeyError, TypeError, ValueError):
            continue
        yield log.get("task", "?"), start, end
    if running:
        task, start = running
        yield task, start, now or datetime.datetime.now()


def minutes_by_task(logs, day, running=None, now=None):
    """{task: minutes} for sessions that started on `day`, largest first."""
    totals = {}
    for task, start, end in _sessions(logs, running, now):
        if start.date() == day:
            totals[task] = totals.get(task, 0) + (end - start).total_seconds() / 60
    return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))


def minutes_by_day(logs, last_day, days=7, running=None, now=None):
    """[(date, minutes)] for the `days` days ending on `last_day`, oldest first."""
    first = last_day - datetime.timedelta(days=days - 1)
    totals = {first + datetime.timedelta(days=i): 0.0 for i in range(days)}
    for _task, start, end in _sessions(logs, running, now):
        if start.date() in totals:
            totals[start.date()] += (end - start).total_seconds() / 60
    return list(totals.items())


def recent_tasks(logs, limit=6):
    """Distinct task names, most recently started first."""
    seen = []
    for task, _start, _end in sorted(_sessions(logs), key=lambda s: s[1], reverse=True):
        if task not in seen:
            seen.append(task)
        if len(seen) == limit:
            break
    return seen


def fmt_minutes(minutes):
    """90.5 -> '1h 30m', 12 -> '12m'."""
    total = int(round(minutes))
    hours, mins = divmod(total, 60)
    return f"{hours}h {mins:02d}m" if hours else f"{mins}m"
