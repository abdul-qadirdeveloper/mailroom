from datetime import date
from pathlib import Path

from mailroom.subscribers import import_results

# My expected answers (from notes/predictions.md): which rows of data/new-signups.csv
# the subscriber model and the loader accept. [] means accepted; any problem means rejected.
# The run date is today's date (my decision).


def read_results() -> dict[str, list[str]]:
    return import_results(Path("data/new-signups.csv").read_text(encoding="utf-8"), date.today())


def test_maria_is_accepted() -> None:
    assert read_results()["Maria Lopez"] == [], "expected Maria to be accepted"


def test_hana_is_rejected_wrong_date_format() -> None:
    assert read_results()["Hana Sato"] != [], "expected Hana to be rejected (date 21/10/2026)"


def test_ines_is_accepted() -> None:
    assert read_results()["Ines Costa"] == [], "expected Ines to be accepted"


def test_omar_is_rejected_one_email_reason_then_group() -> None:
    problems = read_results()["Omar Farooq"]
    assert len(problems) == 2, "expected two reasons: email, then group"
    assert "email:" in problems[0], "expected the first reason to be the email"
    assert "group:" in problems[1], "expected the second reason to be the group"


def test_lena_is_rejected_no_consent() -> None:
    assert read_results()["Lena Weber"] != [], "expected Lena to be rejected"


def test_kofi_is_rejected_unknown_group() -> None:
    assert read_results()["Kofi Mensah"] != [], "expected Kofi to be rejected"


def test_sara_is_rejected_email_not_example_com_then_group() -> None:
    problems = read_results()["Sara Ali"]
    assert len(problems) == 2, "expected two reasons: email, then group"
    assert "email:" in problems[0], "expected the first reason to be the email (not @example.com)"
    assert "group:" in problems[1], "expected the second reason to be the group"


def test_tom_is_rejected_joined_after_the_run_date() -> None:
    assert read_results()["Tom Lee"] == ["joined_on: after the run date"], "expected Tom to be rejected (joined 2027-01-15)"


def test_joined_on_the_run_date_is_accepted() -> None:
    today = date.today()
    text = "first_name,last_name,email,group,joined_on,consent\n"
    text = text + "Rui,Pinto,rui.pinto@example.com,daily-exercisers," + str(today) + ",waitlist form\n"
    assert import_results(text, today)["Rui Pinto"] == [], "expected a row joined on the run date to be accepted"
