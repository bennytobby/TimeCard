import argparse
from tracker import TimeTracker
from logger import Logger
from visualizer import Visualizer

def main():
    parser = argparse.ArgumentParser(description="TimeCard - A CLI time tracker")
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("start").add_argument("task", help="Task name to start")
    subparsers.add_parser("stop", help="Stop tracking the current task")
    subparsers.add_parser("status", help="Show current tracking status")
    subparsers.add_parser("summary", help="Display a summary of time spent")
    subparsers.add_parser("visualize", help="Show a bar chart of time spent")
    subparsers.add_parser("help", help="Show available commands and usage")
    subparsers.add_parser("pause", help="Pause the current task")
    subparsers.add_parser("resume", help="Resume the paused task")
    subparsers.add_parser("reset")
    subparsers.add_parser("export").add_argument("--format", choices=["csv", "json"], required=True)


    args = parser.parse_args()
    tracker = TimeTracker()

    if args.command == "start":
        tracker.start_task(args.task)
    elif args.command == "stop":
        tracker.stop_task()
    elif args.command == "status":
        tracker.get_status()
    elif args.command == "summary":
        tracker.get_summary()
    elif args.command == "visualize":
        visualizer = Visualizer()
        visualizer.plot_summary()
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


def print_help():
    print("Usage:")
    print("  python main.py start <task_name>            Start tracking a task")
    print("  python main.py stop                         Stop the current task")
    print("  python main.py pause                        Pause the current task")
    print("  python main.py resume                       Resume a paused task")
    print("  python main.py status                       Show current tracking status")
    print("  python main.py summary                      Display summary of time spent")
    print("  python main.py visualize                    Show bar chart of time spent")
    print("  python main.py reset                        Clear all logs and paused tasks")
    print("  python main.py export --format <csv|json>   Export logs to CSV or JSON file")



if __name__ == "__main__":
    main()
