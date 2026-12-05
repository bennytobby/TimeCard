"""A sample week of sessions, for screenshots and the web demo."""

import datetime

# (days ago, task, start, end)
SAMPLE_WEEK = [
    (6, "Deep work: thesis", "09:00", "11:40"), (6, "Email", "12:00", "12:30"),
    (5, "Deep work: thesis", "09:30", "10:45"), (5, "Code review", "14:00", "15:10"),
    (4, "Gym", "07:00", "08:00"), (4, "Deep work: thesis", "10:00", "13:20"),
    (3, "Email", "09:00", "09:25"),
    (2, "Deep work: thesis", "08:30", "12:00"), (2, "Code review", "13:00", "14:30"), (2, "Gym", "18:00", "19:00"),
    (1, "Reading", "20:00", "21:15"), (1, "Deep work: thesis", "09:00", "10:30"),
    (0, "Email", "08:40", "09:05"), (0, "Deep work: thesis", "09:10", "11:25"), (0, "Code review", "11:35", "12:20"),
]


def sample_logs(today=None):
    """The sample week as log entries, ending on `today`."""
    today = today or datetime.date.today()
    logs = []
    for ago, task, start, end in SAMPLE_WEEK:
        day = today - datetime.timedelta(days=ago)
        logs.append({"task": task, "start": f"{day}T{start}:00", "end": f"{day}T{end}:00"})
    return logs
