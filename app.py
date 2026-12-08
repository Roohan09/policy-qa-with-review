import argparse
import sqlite3
import sys
from pathlib import Path

from assistant import Gemini, ModelError, Policy, ask
from review import ReviewQueue

PROJECT_DIR = Path(__file__).resolve().parent


def nonempty(value: str) -> str:
    if not value.strip():
        raise argparse.ArgumentTypeError("Enter a non-empty value.")
    return value.strip()


def main() -> int:
    parser = argparse.ArgumentParser(description="Motor insurance policy Q&A")
    parser.add_argument("--db", type=Path, default=PROJECT_DIR / "review.sqlite3")
    commands = parser.add_subparsers(dest="command", required=True)
    question_command = commands.add_parser("ask")
    question_command.add_argument("question", type=nonempty)
    commands.add_parser("doctor", help="Make a live Gemini diagnostic request")
    commands.add_parser("pending")
    status_command = commands.add_parser("status")
    status_command.add_argument("ticket_id", type=int)
    resolve_command = commands.add_parser("resolve")
    resolve_command.add_argument("ticket_id", type=int)
    resolve_command.add_argument("reply", type=nonempty)
    args = parser.parse_args()

    try:
        if args.command == "doctor":
            print(Gemini().check())
            return 0

        queue = ReviewQueue(args.db)

        if args.command == "ask":
            result = ask(args.question, Policy(PROJECT_DIR / "policy.md"), Gemini(), queue)
            if result is not None:
                print(result)
        elif args.command == "pending":
            tickets = queue.pending()
            for ticket in tickets:
                print(f"#{ticket['id']} [{ticket['reason']}] {ticket['question']}")
            if not tickets:
                print("No pending requests.")
        elif args.command == "status":
            ticket = queue.get(args.ticket_id)
            if ticket is None:
                print("Request not found.", file=sys.stderr)
                return 1
            print(f"Request #{ticket['id']} is {ticket['status']}.")
            if ticket["reply"]:
                print(ticket["reply"])
        elif args.command == "resolve":
            if not queue.resolve(args.ticket_id, args.reply):
                print("No pending request with that ID.", file=sys.stderr)
                return 1
            print(f"Resolved request #{args.ticket_id}.")
    except (ModelError, ImportError, OSError, sqlite3.Error, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
