from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

Group = Literal["health-curious", "casual-movers", "daily-exercisers"]
GROUPS: list[Group] = ["health-curious", "casual-movers", "daily-exercisers"]


class Subscriber(BaseModel):
    # the schema: every row from outside must pass these rules before any code uses it
    first_name: str
    last_name: str
    email: str = Field(pattern=r"@example\.com$")  # must end in @example.com
    group: Group  # one of our three groups
    joined_on: date  # a real date, written YYYY-MM-DD
    consent: str = Field(min_length=1)  # not empty


def split_rows(text: str) -> list[dict[str, str]]:
    # raw CSV text into one record per row after the header, still unchecked
    rows: list[dict[str, str]] = []
    for line in text.strip().split("\n"):
        parts = line.strip().split(",")
        if parts[4] != "joined_on":  # skip the header line
            rows = rows + [
                {
                    "first_name": parts[0],
                    "last_name": parts[1],
                    "email": parts[2],
                    "group": parts[3],
                    "joined_on": parts[4],
                    "consent": parts[5],
                }
            ]
    return rows


def parse_subscribers(text: str) -> list[Subscriber]:
    # the raw CSV text is read once, here: every row goes through the model
    subscribers: list[Subscriber] = []
    for row in split_rows(text):
        subscribers = subscribers + [Subscriber.model_validate(row)]
    return subscribers


def import_results(text: str, run_date: date) -> dict[str, list[str]]:
    # each row's full name and its problems; [] means the row was accepted
    # the model checks each row on its own; the loader then checks what the row
    # cannot know by itself: a join date after the run date is refused
    results: dict[str, list[str]] = {}
    for row in split_rows(text):
        name = row["first_name"] + " " + row["last_name"]
        try:
            subscriber = Subscriber.model_validate(row)
            if subscriber.joined_on > run_date:
                results[name] = ["joined_on: after the run date"]
            else:
                results[name] = []
        except ValidationError as error:
            problems: list[str] = []
            for problem in error.errors():
                problems = problems + [str(problem["loc"][0]) + ": " + problem["msg"]]
            results[name] = problems
    return results


def read_import(path: str, run_date: date) -> dict[str, list[str]]:
    return import_results(Path(path).read_text(encoding="utf-8"), run_date)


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
