from dataclasses import dataclass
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


COLUMNS = "first_name,last_name,email,group,joined_on,consent"


@dataclass(frozen=True)
class Row:
    # one row of an import file: its line number (the header is row 1), whose row it is,
    # and its problems; [] means the row was accepted
    number: int
    name: str
    problems: list[str]


@dataclass(frozen=True)
class Import:
    # what an import hands back: the good subscribers, and every row in file order
    subscribers: list[Subscriber]
    rows: list[Row]


def has_right_columns(text: str) -> bool:
    # a wrong header stops the whole import; the commands module decides how
    return text.strip().split("\n")[0].strip() == COLUMNS


def import_subscribers(text: str, run_date: date) -> Import:
    # every row goes through the model; a bad row is reported with its number and the
    # import carries on. The loader also checks what a row cannot know by itself:
    # a join date after the run date is refused
    subscribers: list[Subscriber] = []
    rows: list[Row] = []
    number = 0
    for line in text.strip().split("\n"):
        number = number + 1
        parts = line.strip().split(",")
        if number > 1 and len(parts) != 6:
            rows = rows + [Row(number=number, name="", problems=["expected 6 values, found " + str(len(parts))])]
        if number > 1 and len(parts) == 6:
            record = {
                "first_name": parts[0],
                "last_name": parts[1],
                "email": parts[2],
                "group": parts[3],
                "joined_on": parts[4],
                "consent": parts[5],
            }
            problems: list[str] = []
            try:
                subscriber = Subscriber.model_validate(record)
                if subscriber.joined_on > run_date:
                    problems = ["joined_on: after the run date"]
                else:
                    subscribers = subscribers + [subscriber]
            except ValidationError as error:
                for problem in error.errors():
                    problems = problems + [str(problem["loc"][0]) + ": " + problem["msg"]]
            rows = rows + [Row(number=number, name=parts[0] + " " + parts[1], problems=problems)]
    return Import(subscribers=subscribers, rows=rows)


def import_results(text: str, run_date: date) -> dict[str, list[str]]:
    # each row's full name and its problems; [] means the row was accepted
    results: dict[str, list[str]] = {}
    for row in import_subscribers(text, run_date).rows:
        results[row.name] = row.problems
    return results


def read_file(path: str) -> str:
    # raises FileNotFoundError when there is no such file; the commands module decides how to stop
    return Path(path).read_text(encoding="utf-8")


def read_subscribers() -> list[Subscriber]:
    return parse_subscribers(Path("data/subscribers.csv").read_text(encoding="utf-8"))


def cannot_read_message(path: str) -> str:
    return "Cannot read " + path + ": no such file."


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
