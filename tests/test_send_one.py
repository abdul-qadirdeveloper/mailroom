from mailroom.issue import read_issue
from mailroom.mail_server import auth_header, email_body, send_problems

# My expected answers for `mailroom send-one issues/issue-01.md --to delivered@resend.dev`:
# one email from onboarding@resend.dev, greeting "test", every placeholder filled, the key as a
# Bearer header. Sending works only against localhost, and only to @example.com or @resend.dev.
# A refusal is one plain sentence (the command exits 2).


def one_email() -> dict[str, str]:
    return email_body(read_issue("issues/issue-01.md"), "delivered@resend.dev")


def test_email_is_from_onboarding_at_resend_dev() -> None:
    assert one_email()["from"] == "onboarding@resend.dev"


def test_email_goes_to_the_to_address() -> None:
    assert one_email()["to"] == "delivered@resend.dev"


def test_email_has_the_issue_subject() -> None:
    assert one_email()["subject"] == "10 calm minutes, every day. YoYo40+ is here"


def test_email_greets_test() -> None:
    assert "Hi test," in one_email()["text"]


def test_email_has_no_placeholder_left() -> None:
    assert "{{" not in one_email()["text"], "expected every placeholder filled"


def test_key_goes_in_a_bearer_header() -> None:
    assert auth_header("re_practice") == {"Authorization": "Bearer re_practice"}


def test_localhost_and_resend_dev_may_send() -> None:
    assert send_problems("http://localhost:4000", "delivered@resend.dev") == []


def test_127_0_0_1_counts_as_localhost() -> None:
    assert send_problems("http://127.0.0.1:4000", "delivered@resend.dev") == []


def test_example_com_recipient_may_send() -> None:
    assert send_problems("http://localhost:4000", "ayesha.khan@example.com") == []


def test_real_server_is_refused() -> None:
    assert send_problems("https://api.resend.com", "delivered@resend.dev") == [
        "Refusing to send: RESEND_API_URL must be localhost, not https://api.resend.com."
    ]


def test_name_that_only_starts_with_localhost_is_refused() -> None:
    assert send_problems("http://localhost.evil.example", "delivered@resend.dev") == [
        "Refusing to send: RESEND_API_URL must be localhost, not http://localhost.evil.example."
    ]


def test_gmail_recipient_is_refused() -> None:
    assert send_problems("http://localhost:4000", "sara@gmail.com") == [
        "Refusing to send to sara@gmail.com: only @example.com or @resend.dev."
    ]


def test_recipient_that_only_contains_resend_dev_is_refused() -> None:
    assert send_problems("http://localhost:4000", "x@resend.dev.evil.example") == [
        "Refusing to send to x@resend.dev.evil.example: only @example.com or @resend.dev."
    ]
