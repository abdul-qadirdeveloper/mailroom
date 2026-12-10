import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from mailroom.checks import check_issue
from mailroom.issue import Issue
from mailroom.settings import COMPANY_ADDRESS, UNSUBSCRIBE_URL
from mailroom.subscribers import Subscriber


@dataclass(frozen=True)
class Plan:
    run_date: date
    # the issue's check problems; [] when the issue may go out
    problems: list[str]
    # one entry per subscriber with "to", "subject" and "text"; [] when there are problems
    emails: list[dict[str, str]]


def make_plan(issue: Issue, subscribers: list[Subscriber], run_date: date) -> Plan:
    # the issue is checked first: a failing issue gives no entries
    problems = check_issue(issue)
    if problems != []:
        return Plan(run_date, problems, [])

    subject = ""
    if issue.subject is not None:
        subject = issue.subject
    emails: list[dict[str, str]] = []
    for subscriber in subscribers:
        text = fill_text(issue, subscriber.first_name)
        emails = emails + [{"to": subscriber.email, "subject": subject, "text": text}]
    return Plan(run_date, [], emails)


def fill_text(issue: Issue, first_name: str) -> str:
    # the body with every placeholder filled
    text = issue.body.replace("{{first_name}}", first_name)
    text = text.replace("{{company_address}}", COMPANY_ADDRESS)
    return text.replace("{{unsubscribe_url}}", UNSUBSCRIBE_URL)


def plan_json(plan: Plan) -> str:
    # JSON has no date type, so the run date travels as ISO text, like "2026-12-07"
    return json.dumps({"run_date": str(plan.run_date), "emails": plan.emails}, indent=2, ensure_ascii=False)


def write_plan(plan: Plan, path: str) -> None:
    # creates the folder (like outbox/) if it is not there yet
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(plan_json(plan), encoding="utf-8")
