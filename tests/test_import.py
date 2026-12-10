from datetime import date
from pathlib import Path

from mailroom.subscribers import Import, has_right_columns, import_results, import_subscribers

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


# Bad data is a report, not a crash (my answers, 2026-12-10).
# Rows are counted as lines of the file, with the header as row 1.
# Only a wrong header stops everything; every other problem is reported with its row.


def read_import_report() -> Import:
    return import_subscribers(Path("data/new-signups.csv").read_text(encoding="utf-8"), date.today())


def test_new_signups_gives_two_good_subscribers() -> None:
    assert len(read_import_report().subscribers) == 2, "expected 2 good subscribers (Maria and Ines)"


def test_new_signups_gives_six_rejected_rows() -> None:
    rejected = [row for row in read_import_report().rows if row.problems != []]
    assert len(rejected) == 6, "expected 6 rejected rows"


def test_each_rejected_row_has_its_row_number() -> None:
    rejected = [row.number for row in read_import_report().rows if row.problems != []]
    assert rejected == [3, 4, 5, 6, 7, 8], "expected Omar 3, Lena 4, Kofi 5, Hana 6, Sara 7, Tom 8"


def test_each_problem_names_its_field() -> None:
    omar = read_import_report().rows[1]
    assert omar.name == "Omar Farooq", "expected row 3 to be Omar"
    assert "email:" in omar.problems[0], "expected Omar's first problem to name the email field"
    assert "group:" in omar.problems[1], "expected Omar's second problem to name the group field"


def test_only_tom_joined_after_the_run_date() -> None:
    late = [row.name for row in read_import_report().rows if "joined_on: after the run date" in row.problems]
    assert late == ["Tom Lee"], "expected only Tom to have joined after the run date"


def test_row_with_five_values_is_reported_and_the_import_carries_on() -> None:
    text = "first_name,last_name,email,group,joined_on,consent\n"
    text = text + "Ana,Silva,ana.silva@example.com,health-curious,2026-11-02\n"
    text = text + "Rui,Pinto,rui.pinto@example.com,daily-exercisers,2026-11-03,waitlist form\n"
    result = import_subscribers(text, date(2026, 12, 10))
    assert result.rows[0].number == 2, "expected Ana's row to be row 2"
    assert result.rows[0].problems == ["expected 6 values, found 5"], "expected the short row to be reported"
    assert len(result.subscribers) == 1, "expected Rui (row 3) to still be accepted"


def test_right_columns_are_accepted() -> None:
    assert has_right_columns(Path("data/new-signups.csv").read_text(encoding="utf-8")), "expected the new-signups header to be right"


def test_wrong_columns_are_refused() -> None:
    text = "first_name,last_name,email,group,joined,consent\n"
    assert not has_right_columns(text), "expected a header with 'joined' instead of 'joined_on' to be refused"
