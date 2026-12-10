from mailroom.issue import read_issue

# My expected answers for the Issue class.


def test_issue_01_has_one_link() -> None:
    issue = read_issue("issues/issue-01.md")
    assert issue.links == ["https://yoyo40plus.example/app"], "expected one link, the YoYo40+ app one"


def test_personalize_puts_first_name_and_leaves_unsubscribe_url() -> None:
    issue = read_issue("issues/issue-01.md")
    text = issue.personalize("Ayesha")
    assert "Hi Ayesha," in text, "expected Ayesha where {{first_name}} was"
    assert "{{first_name}}" not in text, "expected no {{first_name}} left"
    assert "{{unsubscribe_url}}" in text, "expected {{unsubscribe_url}} left as it is"
