import httpx

from mailroom.issue import Issue
from mailroom.plan import fill_text
from mailroom.settings import FROM_ADDRESS

# the practice sends greet the reader with this name
PRACTICE_FIRST_NAME = "test"


def email_body(issue: Issue, to: str) -> dict[str, str]:
    # the JSON body of POST /emails for one email
    subject = ""
    if issue.subject is not None:
        subject = issue.subject
    return {"from": FROM_ADDRESS, "to": to, "subject": subject, "text": fill_text(issue, PRACTICE_FIRST_NAME)}


def auth_header(key: str) -> dict[str, str]:
    return {"Authorization": "Bearer " + key}


def is_localhost(url: str) -> bool:
    # "http://localhost:4000" yes; "http://localhost.evil.example" no
    for host in ["http://localhost", "http://127.0.0.1"]:
        if url == host or url.startswith(host + ":") or url.startswith(host + "/"):
            return True
    return False


def is_allowed_recipient(to: str) -> bool:
    return to.endswith("@example.com") or to.endswith("@resend.dev")


def send_problems(url: str, to: str) -> list[str]:
    # [] when this email may be sent
    problems: list[str] = []
    if not is_localhost(url):
        problems = problems + ["Refusing to send: RESEND_API_URL must be localhost, not " + url + "."]
    if not is_allowed_recipient(to):
        problems = problems + ["Refusing to send to " + to + ": only @example.com or @resend.dev."]
    return problems


def post_email(url: str, key: str, body: dict[str, str]) -> httpx.Response:
    # POST /emails creates (sends) one email
    return httpx.post(url + "/emails", json=body, headers=auth_header(key))


def get_email(url: str, key: str, email_id: str) -> httpx.Response:
    # GET /emails/<id> reads one email back
    return httpx.get(url + "/emails/" + email_id, headers=auth_header(key))
