#!/usr/bin/env python3
"""Daily Tasks Manager - A CLI tool for managing and summarizing daily tasks."""

import json
import os
import sys
import argparse
from datetime import date, datetime
from enum import Enum


TASKS_FILE = os.path.join(os.path.dirname(__file__), "tasks.json")

TODAY = date.today().isoformat()


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


PRIORITY_ORDER = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def _load() -> dict:
    if not os.path.exists(TASKS_FILE):
        return {"tasks": []}
    with open(TASKS_FILE, "r") as f:
        return json.load(f)


def _save(data: dict) -> None:
    with open(TASKS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def _next_id(tasks: list) -> int:
    return max((t["id"] for t in tasks), default=0) + 1


# ---------------------------------------------------------------------------
# Core operations
# ---------------------------------------------------------------------------

def add_task(title: str, description: str = "", priority: str = "medium",
             category: str = "general", due: str | None = None) -> dict:
    """Add a new task and return it."""
    data = _load()
    task = {
        "id": _next_id(data["tasks"]),
        "title": title,
        "description": description,
        "priority": Priority(priority).value,
        "category": category,
        "due_date": due or TODAY,
        "completed": False,
        "completed_at": None,
        "created_at": datetime.now().isoformat(),
    }
    data["tasks"].append(task)
    _save(data)
    return task


def complete_task(task_id: int) -> dict | None:
    """Mark a task as completed. Returns the task or None if not found."""
    data = _load()
    for task in data["tasks"]:
        if task["id"] == task_id:
            task["completed"] = True
            task["completed_at"] = datetime.now().isoformat()
            _save(data)
            return task
    return None


def remove_task(task_id: int) -> bool:
    """Delete a task by ID. Returns True if removed."""
    data = _load()
    before = len(data["tasks"])
    data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
    if len(data["tasks"]) < before:
        _save(data)
        return True
    return False


def list_tasks(
    filter_date: str | None = None,
    show_completed: bool = False,
    category: str | None = None,
) -> list:
    """Return tasks filtered by date, completion status, and category."""
    data = _load()
    tasks = data["tasks"]

    if filter_date:
        tasks = [t for t in tasks if t["due_date"] == filter_date]
    if not show_completed:
        tasks = [t for t in tasks if not t["completed"]]
    if category:
        tasks = [t for t in tasks if t["category"] == category]

    tasks.sort(key=lambda t: PRIORITY_ORDER.get(t["priority"], 99))
    return tasks


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def daily_summary(target_date: str = TODAY) -> str:
    """Build a plain-text daily summary for the given date."""
    data = _load()
    day_tasks = [t for t in data["tasks"] if t["due_date"] == target_date]

    completed = [t for t in day_tasks if t["completed"]]
    pending = [t for t in day_tasks if not t["completed"]]
    pending.sort(key=lambda t: PRIORITY_ORDER.get(t["priority"], 99))

    lines = [
        f"=== Daily Summary for {target_date} ===",
        f"Total: {len(day_tasks)}  |  Done: {len(completed)}  |  Pending: {len(pending)}",
        "",
    ]

    if pending:
        lines.append("-- Pending Tasks --")
        for t in pending:
            pri = t["priority"].upper()
            lines.append(f"  [{pri}] #{t['id']} {t['title']}  ({t['category']})")
            if t["description"]:
                lines.append(f"        {t['description']}")

    if completed:
        lines.append("")
        lines.append("-- Completed Tasks --")
        for t in completed:
            lines.append(f"  [DONE] #{t['id']} {t['title']}")

    if not day_tasks:
        lines.append("No tasks scheduled for this day.")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Display helpers
# ---------------------------------------------------------------------------

def _print_task(task: dict) -> None:
    status = "✓" if task["completed"] else "○"
    pri = task["priority"].upper()
    print(f"  {status} #{task['id']:>3}  [{pri:<6}]  {task['title']}  ({task['category']})")
    if task["description"]:
        print(f"            {task['description']}")
    print(f"            Due: {task['due_date']}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="daily_tasks",
        description="Daily Tasks Manager",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # add
    p_add = sub.add_parser("add", help="Add a new task")
    p_add.add_argument("title", help="Task title")
    p_add.add_argument("-d", "--description", default="", help="Task description")
    p_add.add_argument(
        "-p", "--priority",
        choices=[p.value for p in Priority],
        default="medium",
        help="Priority (default: medium)",
    )
    p_add.add_argument("-c", "--category", default="general", help="Category tag")
    p_add.add_argument("--due", default=None, help="Due date YYYY-MM-DD (default: today)")

    # complete
    p_done = sub.add_parser("complete", help="Mark a task as completed")
    p_done.add_argument("id", type=int, help="Task ID")

    # remove
    p_rm = sub.add_parser("remove", help="Delete a task")
    p_rm.add_argument("id", type=int, help="Task ID")

    # list
    p_list = sub.add_parser("list", help="List tasks")
    p_list.add_argument("--date", default=None, help="Filter by date (default: all)")
    p_list.add_argument("--today", action="store_true", help="Filter to today's tasks")
    p_list.add_argument("--all", dest="show_all", action="store_true",
                        help="Include completed tasks")
    p_list.add_argument("-c", "--category", default=None, help="Filter by category")

    # summary
    p_sum = sub.add_parser("summary", help="Print daily summary")
    p_sum.add_argument("--date", default=TODAY, help="Date to summarise (default: today)")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "add":
        task = add_task(
            title=args.title,
            description=args.description,
            priority=args.priority,
            category=args.category,
            due=args.due,
        )
        print(f"Added task #{task['id']}: {task['title']}")

    elif args.command == "complete":
        task = complete_task(args.id)
        if task:
            print(f"Completed task #{task['id']}: {task['title']}")
        else:
            print(f"Task #{args.id} not found.", file=sys.stderr)
            return 1

    elif args.command == "remove":
        if remove_task(args.id):
            print(f"Removed task #{args.id}.")
        else:
            print(f"Task #{args.id} not found.", file=sys.stderr)
            return 1

    elif args.command == "list":
        filter_date = TODAY if args.today else args.date
        tasks = list_tasks(
            filter_date=filter_date,
            show_completed=args.show_all,
            category=args.category,
        )
        if not tasks:
            print("No tasks found.")
        else:
            label = f"for {filter_date}" if filter_date else "all dates"
            print(f"Tasks ({label}):")
            for t in tasks:
                _print_task(t)

    elif args.command == "summary":
        print(daily_summary(args.date))

    return 0


if __name__ == "__main__":
    sys.exit(main())
