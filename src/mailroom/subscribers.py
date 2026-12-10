from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

GROUPS: list[str] = ["health-curious", "casual-movers", "daily-exercisers"]


@dataclass(frozen=True)
class Subscriber:
    first_name: str
    last_name: str
    email: str
    group: str
    joined_on: date
    consent: str


def parse_subscribers(text: str) -> list[Subscriber]:
    # the raw CSV text is read once, here: one Subscriber per row after the header
    subscribers: list[Subscriber] = []
    for line in text.strip().split("\n"):
        parts = line.strip().split(",")
        if parts[4] != "joined_on":  # skip the header line
            subscribers = subscribers + [
                Subscriber(
                    first_name=parts[0],
                    last_name=parts[1],
                    email=parts[2],
                    group=parts[3],
                    joined_on=date.fromisoformat(parts[4]),
                    consent=parts[5],
                )
            ]
    return subscribers


def read_subscribers() -> list[Subscriber]:
    return parse_subscribers(Path("data/subscribers.csv").read_text(encoding="utf-8"))


def count_total(subscribers: list[Subscriber]) -> int:
    return len(subscribers)


def count_in_group(subscribers: list[Subscriber], group: str) -> int:
    count = 0
    for subscriber in subscribers:
        if subscriber.group == group:
            count = count + 1
    return count


def count_joined_since(subscribers: list[Subscriber], run_date: date, days: int) -> int:
    cutoff = run_date - timedelta(days=days)
    count = 0
    for subscriber in subscribers:
        if subscriber.joined_on >= cutoff:
            count = count + 1
    return count
