"""Where TimeCard keeps its files.

Everything lives in one folder so `timecard` works the same from any
directory: `~/.timecard` by default, or the folder named in TIMECARD_HOME.
"""

import os
from pathlib import Path


def data_dir():
    folder = Path(os.environ.get("TIMECARD_HOME") or Path.home() / ".timecard")
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def data_file(name):
    return str(data_dir() / name)
