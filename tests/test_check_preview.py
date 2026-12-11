from mailroom.checks import check_preview
from mailroom.issue import Issue, parse_issue

# Rule 2: the second line is "Preview: ..." of 90 characters or fewer.
# Only the text after "Preview: " is counted.
# check_preview returns a list of problems, empty when the preview is fine.


def test_preview_from_issue_01_is_fine() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 minutes a day to support staying strong, active and on your own two feet.\n"
    )
    assert check_preview(parse_issue(issue)) == [], "expected no problems (76 characters)"


def test_preview_of_91_characters_is_a_problem() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 minutes a day to support staying strong, active and on your own two feet, from today on.\n"
    )
    assert check_preview(parse_issue(issue)) == ["Problem: preview is 91 characters, the limit is 90"], "expected a too-long problem"


# Rule 2 also: the preview must not repeat the subject.
# Capitals do not matter, and a preview that starts with the whole subject repeats it.
# A missing Subject or Preview line gives no repeat problem (rules 1 and 2 report it).


def test_preview_different_from_subject_is_fine() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 minutes a day to support staying strong, active and on your own two feet.\n"
    )
    assert check_preview(parse_issue(issue)) == [], "expected no problems (issue-01's subject and preview differ)"


def test_preview_same_as_subject_is_a_problem() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 calm minutes, every day. YoYo40+ is here\n"
    )
    assert check_preview(parse_issue(issue)) == ["Problem: preview repeats the subject"], "expected a repeat problem"


def test_preview_same_as_subject_in_other_capitals_is_a_problem() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 CALM minutes, every day. YoYo40+ is here\n"
    )
    assert check_preview(parse_issue(issue)) == ["Problem: preview repeats the subject"], "expected a repeat problem (capitals do not matter)"


def test_preview_starting_with_the_whole_subject_is_a_problem() -> None:
    issue = (
        "Subject: 10 calm minutes, every day. YoYo40+ is here\n"
        "Preview: 10 calm minutes, every day. YoYo40+ is here. Start today.\n"
    )
    assert check_preview(parse_issue(issue)) == ["Problem: preview repeats the subject"], "expected a repeat problem (starts with the subject)"


def test_no_preview_line_gives_no_repeat_problem() -> None:
    issue = "Subject: 10 calm minutes, every day. YoYo40+ is here\n\nHi {{first_name}},\n"
    assert check_preview(parse_issue(issue)) == ["Problem: no Preview line"], "expected only the missing-line problem"


def test_no_subject_gives_no_repeat_problem() -> None:
    # parse_issue reads a Preview line only after a Subject line, so the Issue is built directly
    issue = Issue(None, "10 calm minutes, every day. YoYo40+ is here", "Hi {{first_name}},\n", [])
    assert check_preview(issue) == [], "expected no repeat problem (rule 1 reports the missing subject)"
