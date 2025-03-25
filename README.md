# TimeCard

**TimeCard** is a lightweight, command-line-based personal time tracking tool that helps you monitor how you spend your day. Easily start, stop, and summarize tasks, and gain insights into your productivity with clean visualizations.

## Features

- Start and stop timing tasks via CLI
- Automatically logs sessions to a local JSON file
- View summaries by day or week
- Visual reports using `matplotlib`

## Tech Stack

- Python 3.8+
- `argparse` for CLI
- `json` for persistent storage
- `matplotlib` for visualization

## Installation

```bash
git clone https://github.com/yourusername/timecard.git
cd timecard
pip install -r requirements.txt
```

## Usage

```bash
python main.py start "Task Name"
python main.py stop
python main.py status
python main.py summary --timeframe week
python main.py visualize
```

## Log Format (`logs.json`)

```json
[
  {
    "task": "Fill Taxes",
    "start": "2025-03-24T10:00:00",
    "end": "2025-03-24T11:15:00"
  }
]
```
