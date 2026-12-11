from mailroom.checks import check_link
from mailroom.issue import parse_issue

# Rule 4: exactly one main link, written as [Button text](https://...).
# check_link returns a list of problems, empty when there is exactly one link.


def test_one_link_from_issue_01_is_fine() -> None:
    issue = "Hi {{first_name}},\n\n[Download YoYo40+](https://yoyo40plus.example/app)\n\nSee you on your walk."
    assert check_link(parse_issue(issue)) == [], "expected no problems (1 link)"


def test_two_links_is_a_problem() -> None:
    issue = (
        "Hi {{first_name}},\n\n"
        "[Download YoYo40+](https://yoyo40plus.example/app)\n\n"
        "See you on your walk.\n\n"
        "[Read the guide](https://yoyo40plus.example/guide)\n"
    )
    assert check_link(parse_issue(issue)) == ["Problem: found 2 links, need exactly 1"], "expected a two-links problem"


def test_one_http_link_is_a_problem() -> None:
    issue = "Hi {{first_name}},\n\n[Download YoYo40+](http://yoyo40plus.example/app)\n\nSee you on your walk."
    assert check_link(parse_issue(issue)) == [
        "Problem: link http://yoyo40plus.example/app is not https"
    ], "expected an http problem (the count of 1 is fine)"


def test_two_links_one_http_is_two_problems() -> None:
    issue = (
        "Hi {{first_name}},\n\n"
        "[Download YoYo40+](https://yoyo40plus.example/app)\n\n"
        "See you on your walk.\n\n"
        "[Read the guide](http://yoyo40plus.example/guide)\n"
    )
    assert check_link(parse_issue(issue)) == [
        "Problem: found 2 links, need exactly 1",
        "Problem: link http://yoyo40plus.example/guide is not https",
    ], "expected the count problem, then the http problem"
