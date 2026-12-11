import asyncio
import os
import sys
import time
from datetime import date

import httpx

from mailroom.checks import check_issue
from mailroom.dates import next_send
from mailroom.issue import read_issue
from mailroom.mail_server import (
    email_body,
    get_email,
    not_running_message,
    post_email,
    refused_message,
    send_plan,
    send_problems,
    unknown_id_message,
)
from mailroom.retrying import issue_name
from mailroom.settings import DEFAULT_API_KEY, DEFAULT_API_URL, DEFAULT_TIMEOUT
from mailroom.plan import make_plan, write_plan
from mailroom.report import make_sent, read_sent, report_lines, write_sent
from mailroom.subscribers import (
    GROUPS,
    count_in_group,
    count_joined_since,
    count_total,
    COLUMNS,
    has_right_columns,
    import_subscribers,
    cannot_read_message,
    parse_subscribers,
    read_file,
)
from mailroom.guard import guard_problems


def read_run_date() -> date:
    # the command line is the only place that may read today's date
    run_date = date.today()
    i = 2
    while i < len(sys.argv) - 1:
        if sys.argv[i] == "--run-date":
            run_date = date.fromisoformat(sys.argv[i + 1])
        i = i + 1
    return run_date


def read_subscribers_path(args: list[str]) -> str:
    # --subscribers <file> names the subscriber file; without it, data/subscribers.csv
    path = "data/subscribers.csv"
    i = 2
    while i < len(args) - 1:
        if args[i] == "--subscribers":
            path = args[i + 1]
        i = i + 1
    return path


def main() -> None:
    command = ""
    if len(sys.argv) > 1:
        command = sys.argv[1]

    if command == "next-send":
        print("Next send:", next_send(read_run_date()))

    if command == "subscribers":
        subscribers_path = read_subscribers_path(sys.argv)
        try:
            subscribers = parse_subscribers(read_file(subscribers_path))
        except FileNotFoundError:
            print(cannot_read_message(subscribers_path))
            sys.exit(2)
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

    if command == "send":
        if len(sys.argv) < 3:
            print("Usage: mailroom send <issue file> [--dry-run] [--run-date YYYY-MM-DD] [--latency 0.3] [--at-once 5] [--timeout 5]")
            sys.exit(1)
        path = sys.argv[2]
        try:
            issue = read_issue(path)
        except FileNotFoundError:
            print("Cannot send " + path + ": no such file.")
            sys.exit(2)
        run_date = read_run_date()
        subscribers_path = read_subscribers_path(sys.argv)
        try:
            result = import_subscribers(read_file(subscribers_path), run_date)
        except FileNotFoundError:
            print(cannot_read_message(subscribers_path))
            sys.exit(2)
        subscribers = result.subscribers
        # the issue is checked first: a failing issue writes no plan
        plan = make_plan(issue, result.subscribers, run_date)
        if plan.problems != []:
            for problem in plan.problems:
                print(problem)
            print("No plan written.")
            sys.exit(1)
        # a bad subscriber row is left out of the plan and reported with its row
        for row in result.rows:
            if row.problems != []:
                if row.name == "":
                    print("Row " + str(row.number) + ": left out, " + row.problems[0])
                else:
                    print("Row " + str(row.number) + ", " + row.name + ": left out")
                    for problem in row.problems:
                        print("  " + problem)
        if "--dry-run" in sys.argv:
            write_plan(plan, "outbox/plan.json")
            print("Wrote " + str(len(plan.emails)) + " emails to outbox/plan.json, run date " + str(run_date) + ".")
            sys.exit(0)

        # Optional: --latency 0.3 (seconds to wait before each request) --at-once 5 (one by one without it)
        # --timeout 5 (seconds one try may take)
        latency = 0.0
        at_once = 1
        timeout = DEFAULT_TIMEOUT
        i = 3
        while i < len(sys.argv) - 1:
            if sys.argv[i] == "--latency":
                latency = float(sys.argv[i + 1])
            if sys.argv[i] == "--at-once":
                at_once = int(sys.argv[i + 1])
            if sys.argv[i] == "--timeout":
                timeout = float(sys.argv[i + 1])
            i = i + 1
        # the address and the key come from the environment; sending works only against localhost
        url = os.environ.get("RESEND_API_URL", DEFAULT_API_URL)
        key = os.environ.get("RESEND_API_KEY", DEFAULT_API_KEY)
        refusals: list[str] = []
        for email in plan.emails:
            for refusal in send_problems(url, email["to"]):
                if refusal not in refusals:
                    refusals = refusals + [refusal]
        if refusals != []:
            for refusal in refusals:
                print(refusal)
            sys.exit(2)
        start = time.perf_counter()
        try:
            results = asyncio.run(send_plan(url, key, latency, plan.emails, at_once, issue_name(path), timeout))
        except httpx.ConnectError:
            print(not_running_message(url))
            sys.exit(2)
        seconds = round(time.perf_counter() - start, 1)
        # no email reached the server at all, even after retries: the server is not running
        reached = 0
        for result in results:
            if not result.detail.startswith("no connection"):
                reached = reached + 1
        if reached == 0:
            print(not_running_message(url))
            sys.exit(2)
        # what happened to every email is kept for `mailroom report`, replacing the last send's file
        write_sent(make_sent(results, subscribers), "outbox/sent.json")
        # every email is reported in the plan's order, with its tries when it took more than one
        sent = 0
        for result in results:
            if result.status_code == 200:
                sent = sent + 1
                print("Sent to " + result.to + ": 200 " + result.detail)
            else:
                print("Not sent to " + result.to + ": " + str(result.status_code) + " " + result.detail)
        if sent == len(results):
            print("Sent " + str(sent) + " emails in " + str(seconds) + " seconds.")
            sys.exit(0)
        print("Sent " + str(sent) + " of " + str(len(results)) + " emails in " + str(seconds) + " seconds.")
        sys.exit(1)

    if command == "send-one":
        to = ""
        i = 3
        while i < len(sys.argv) - 1:
            if sys.argv[i] == "--to":
                to = sys.argv[i + 1]
            i = i + 1
        if len(sys.argv) < 3 or to == "":
            print("Usage: mailroom send-one <issue file> --to <address>")
            sys.exit(1)
        path = sys.argv[2]
        try:
            issue = read_issue(path)
        except FileNotFoundError:
            print("Cannot send " + path + ": no such file.")
            sys.exit(2)
        # the issue is checked first: a failing issue is not sent
        problems = check_issue(issue)
        if problems != []:
            for problem in problems:
                print(problem)
            print("Not sent.")
            sys.exit(1)
        # the address and the key come from the environment; sending works only against localhost
        url = os.environ.get("RESEND_API_URL", DEFAULT_API_URL)
        key = os.environ.get("RESEND_API_KEY", DEFAULT_API_KEY)
        refusals = send_problems(url, to)
        if refusals != []:
            for refusal in refusals:
                print(refusal)
            sys.exit(2)
        try:
            response = post_email(url, key, email_body(issue, to))
        except httpx.ConnectError:
            print(not_running_message(url))
            sys.exit(2)
        # each status is handled on purpose; a 4xx is never retried
        if response.status_code == 422:
            print(refused_message(422, response.json()["message"]))
            sys.exit(1)
        print("Status code:", response.status_code)
        if response.status_code != 200:
            print(response.text)
            sys.exit(1)
        email_id = response.json()["id"]
        print("Id:", email_id)
        # read the email back to see what the server did with it
        try:
            check = get_email(url, key, email_id)
        except httpx.ConnectError:
            print(not_running_message(url))
            sys.exit(2)
        if check.status_code == 404:
            print(unknown_id_message(email_id))
            sys.exit(1)
        if check.status_code != 200:
            print("Could not read the email back: status code", check.status_code)
            sys.exit(1)
        print("Email status:", check.json()["status"])
        sys.exit(0)

    if command == "report":
        # reads what the last real send kept in outbox/sent.json
        try:
            emails = read_sent("outbox/sent.json")
        except FileNotFoundError:
            print("Cannot report: no outbox/sent.json yet. Run mailroom send first.")
            sys.exit(2)
        lines = report_lines(emails)
        for line in lines:
            print(line)
        if "No failures." in lines:
            sys.exit(0)
        sys.exit(1)

    if command == "guard":
        # a Claude Code hook hands over its tool call as JSON on standard input;
        # exit 2 blocks the call, and what goes to standard error is told to Claude
        problems = guard_problems(sys.stdin.read())
        if problems != []:
            for problem in problems:
                print(problem, file=sys.stderr)
            sys.exit(2)
        sys.exit(0)

    if command != "guard" and command != "next-send" and command != "subscribers" and command != "check" and command != "import" and command != "send" and command != "send-one" and command != "report":
        print("Hello from mailroom!")
