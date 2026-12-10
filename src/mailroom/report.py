import json
from dataclasses import dataclass
from pathlib import Path

from mailroom.sending import Sent
from mailroom.subscribers import GROUPS, Subscriber


@dataclass(frozen=True)
class SentEmail:
    # what happened to one email of a real send, as kept in outbox/sent.json
    id: str  # "" when the email was not sent
    to: str
    group: str
    status: int  # the status code; 0 means no answer
    message: str  # the server's message when the email was not sent, "" when it was


def make_sent(results: list[Sent], subscribers: list[Subscriber]) -> list[SentEmail]:
    # each result gets its recipient's group, found by the email address
    groups: dict[str, str] = {}
    for subscriber in subscribers:
        groups[subscriber.email] = subscriber.group
    emails: list[SentEmail] = []
    for result in results:
        if result.status_code == 200:
            emails = emails + [SentEmail(result.detail, result.to, groups.get(result.to, ""), 200, "")]
        else:
            emails = emails + [SentEmail("", result.to, groups.get(result.to, ""), result.status_code, result.detail)]
    return emails


def sent_json(emails: list[SentEmail]) -> str:
    entries: list[dict[str, str | int]] = []
    for email in emails:
        entries = entries + [
            {"id": email.id, "to": email.to, "group": email.group, "status": email.status, "message": email.message}
        ]
    return json.dumps(entries, indent=2, ensure_ascii=False)


def write_sent(emails: list[SentEmail], path: str) -> None:
    # replaces the file from the last send; creates the folder (like outbox/) if it is not there yet
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(sent_json(emails), encoding="utf-8")


def parse_sent(text: str) -> list[SentEmail]:
    # the text of sent.json is turned into SentEmail objects once, here
    emails: list[SentEmail] = []
    for entry in json.loads(text):
        emails = emails + [SentEmail(entry["id"], entry["to"], entry["group"], entry["status"], entry["message"])]
    return emails


def read_sent(path: str) -> list[SentEmail]:
    return parse_sent(Path(path).read_text(encoding="utf-8"))


def report_lines(emails: list[SentEmail]) -> list[str]:
    # how many each group got (status 200 only), then every failure in the send's order
    lines: list[str] = []
    for group in GROUPS:
        got = 0
        for email in emails:
            if email.group == group and email.status == 200:
                got = got + 1
        lines = lines + [group + ": " + str(got)]
    failures: list[str] = []
    for email in emails:
        if email.status != 200:
            failures = failures + ["  " + email.to + ": " + str(email.status) + " " + email.message]
    if failures == []:
        return lines + ["No failures."]
    return lines + ["Failures:"] + failures
