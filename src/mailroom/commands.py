import sys
from datetime import date

from mailroom.checks import check_issue
from mailroom.dates import next_send
from mailroom.issue import read_issue
from mailroom.subscribers import (
    GROUPS,
    count_in_group,
    count_joined_since,
    count_total,
    COLUMNS,
    has_right_columns,
    import_subscribers,
    read_file,
    read_subscribers,
)


def read_run_date() -> date:
    # the command line is the only place that may read today's date
    run_date = date.today()
    i = 2
    while i < len(sys.argv) - 1:
        if sys.argv[i] == "--run-date":
            run_date = date.fromisoformat(sys.argv[i + 1])
        i = i + 1
    return run_date


def main() -> None:
    command = ""
    if len(sys.argv) > 1:
        command = sys.argv[1]

    if command == "next-send":
        print("Next send:", next_send(read_run_date()))

    if command == "subscribers":
        subscribers = read_subscribers()
        print("Total:", count_total(subscribers))
        for group in GROUPS:
            print(group + ":", count_in_group(subscribers, group))

        # Optional: --since-days 30 --run-date 2026-11-20
        since_days = 0
        i = 2
        while i < len(sys.argv) - 1:
            if sys.argv[i] == "--since-days":
                since_days = int(sys.argv[i + 1])
            i = i + 1
        if since_days > 0:
            print("Joined in the last", since_days, "days:", count_joined_since(subscribers, read_run_date(), since_days))

    if command == "check":
        if len(sys.argv) < 3:
            print("Usage: mailroom check <issue file>")
            sys.exit(1)
        problems = check_issue(read_issue(sys.argv[2]))
        if problems == []:
            print("OK")
            sys.exit(0)
        for problem in problems:
            print(problem)
        sys.exit(1)

    if command == "import":
        if len(sys.argv) < 3:
            print("Usage: mailroom import <file> [--run-date YYYY-MM-DD]")
            sys.exit(1)
        path = sys.argv[2]
        # a user's mistake stops with one plain sentence and exit 2, never a traceback
        try:
            text = read_file(path)
        except FileNotFoundError:
            print("Cannot import " + path + ": no such file.")
            sys.exit(2)
        if not has_right_columns(text):
            print("Cannot import " + path + ": the columns must be " + COLUMNS + ".")
            sys.exit(2)
        # bad rows are a report: every row is printed, then exit 1 if any was rejected
        result = import_subscribers(text, read_run_date())
        rejected = 0
        for row in result.rows:
            if row.problems == []:
                print("Row " + str(row.number) + ", " + row.name + ": accepted")
            else:
                rejected = rejected + 1
                if row.name == "":  # a row with the wrong number of values has no name
                    print("Row " + str(row.number) + ": " + row.problems[0])
                else:
                    print("Row " + str(row.number) + ", " + row.name + ": rejected")
                    for problem in row.problems:
                        print("  " + problem)
        if rejected > 0:
            sys.exit(1)
        sys.exit(0)

    if command != "next-send" and command != "subscribers" and command != "check" and command != "import":
        print("Hello from mailroom!")
