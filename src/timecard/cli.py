import argparse
import sys

from timecard import __version__
from timecard.tracker import TimeTracker

def main(argv=None):
    parser = argparse.ArgumentParser(description="TimeCard - A CLI time tracker")
    parser.add_argument("--version", action="version", version=f"timecard {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("start").add_argument("task", help="Task name to start")
    subparsers.add_parser("stop", help="Stop tracking the current task")
    subparsers.add_parser("status", help="Show current tracking status")
    _add_span_options(subparsers.add_parser("summary", help="Show time per task (today unless --week or --all)"))
    visualize = subparsers.add_parser("visualize", help="Show a bar chart of time per task (today unless --week or --all)")
    visualize.add_argument(
        "--save", metavar="PATH", help="Save the chart as an image instead of opening a window"
    )
    _add_span_options(visualize)
    subparsers.add_parser("ui", help="Open the dashboard (same as running timecard on its own)")
    subparsers.add_parser("help", help="Show available commands and usage")
    subparsers.add_parser("pause", help="Pause the current task")
    subparsers.add_parser("resume", help="Resume the paused task")
    subparsers.add_parser("reset")
    subparsers.add_parser("export").add_argument("--format", choices=["csv", "json"], required=True)


    args = parser.parse_args(argv)

    interactive = sys.stdin.isatty() and sys.stdout.isatty()
    if args.command == "ui" or (args.command is None and interactive):
        from timecard.app import run

        run()
        return

    tracker = TimeTracker()

    if args.command == "start":
        tracker.start_task(args.task)
    elif args.command == "stop":
        tracker.stop_task()
    elif args.command == "status":
        tracker.get_status()
    elif args.command == "summary":
        tracker.get_summary(span=args.span)
    elif args.command == "visualize":
        from timecard.visualizer import Visualizer

        visualizer = Visualizer()
        visualizer.plot_summary(save_to=args.save, span=args.span)
    elif args.command == "help" or args.command is None:
        print_help()
    elif args.command == "pause":
        tracker.pause_task()
    elif args.command == "resume":
        tracker.resume_task()
    elif args.command == "reset":
        tracker.reset_logs()
    elif args.command == "export":
        tracker.export_logs(args.format)
    else:
        parser.print_help()


def _add_span_options(subparser):
    span = subparser.add_mutually_exclusive_group()
    span.add_argument("--week", dest="span", action="store_const", const="week",
                      help="Cover the last 7 days, today included")
    span.add_argument("--all", dest="span", action="store_const", const="all",
                      help="Cover every session ever logged")
    subparser.set_defaults(span="day")


def print_help():
    print("Usage:")
    print("  timecard                              Open the dashboard")
    print("  timecard start <task_name>            Start tracking a task")
    print("  timecard stop                         Stop the current task")
    print("  timecard pause                        Pause the current task")
    print("  timecard resume                       Resume a paused task")
    print("  timecard status                       Show current tracking status")
    print("  timecard summary [--week|--all]       Time per task today (or last 7 days, or all time)")
    print("  timecard visualize [--week|--all]     Bar chart of the same totals")
    print("                     [--save PATH]      Save the chart as an image instead")
    print("  timecard reset                        Clear all logs and paused tasks")
    print("  timecard export --format <csv|json>   Export logs to CSV or JSON file")



if __name__ == "__main__":
    main()
