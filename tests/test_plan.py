import json
from datetime import date

from mailroom.issue import parse_issue, read_issue
from mailroom.plan import make_plan, plan_json
from mailroom.subscribers import read_subscribers

# My expected answers for `mailroom send issues/issue-01.md --dry-run --run-date 2026-12-07`:
# one entry per subscriber in data/subscribers.csv (24), each with to, subject and the text
# with every placeholder filled, plus the run date as ISO text. An issue that fails the
# check gives no plan.

RUN_DATE = date(2026, 12, 7)


def good_plan_emails() -> list[dict[str, str]]:
    return make_plan(read_issue("issues/issue-01.md"), read_subscribers(), RUN_DATE).emails


def test_plan_has_one_entry_per_subscriber() -> None:
    assert len(good_plan_emails()) == 24, "expected 24 entries, one per subscriber"


def test_first_entry_goes_to_ayesha() -> None:
    assert good_plan_emails()[0]["to"] == "ayesha.khan@example.com"


def test_first_entry_greets_ayesha() -> None:
    assert "Hi Ayesha" in good_plan_emails()[0]["text"]


def test_entry_has_the_issue_subject() -> None:
    assert good_plan_emails()[0]["subject"] == "10 calm minutes, every day. YoYo40+ is here"


def test_entry_has_the_company_address() -> None:
    assert "12 Leaf Lane, Portland, OR 97201" in good_plan_emails()[0]["text"]


def test_entry_has_the_unsubscribe_link() -> None:
    assert "Unsubscribe: https://yoyo40plus.example/unsubscribe" in good_plan_emails()[0]["text"]


def test_entry_has_no_placeholder_left() -> None:
    assert "{{" not in good_plan_emails()[0]["text"], "expected every placeholder filled"


def test_plan_file_has_run_date_as_iso_text() -> None:
    plan = make_plan(read_issue("issues/issue-01.md"), read_subscribers(), RUN_DATE)
    assert json.loads(plan_json(plan))["run_date"] == "2026-12-07"


def test_issue_that_fails_the_check_gives_no_plan() -> None:
    # no Subject or Preview line, no greeting: the check fails
    bad_issue = parse_issue("Hello there")
    plan = make_plan(bad_issue, read_subscribers(), RUN_DATE)
    assert plan.problems != [], "expected the check's problems"
    assert plan.emails == [], "expected no entries, so nothing is written"
