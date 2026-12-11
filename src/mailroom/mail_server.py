import asyncio

import httpx

from mailroom.issue import Issue
from mailroom.plan import fill_text
from mailroom.retrying import NO_ANSWER, RetryingSender, idempotency_key
from mailroom.sending import Sent, send_all
from mailroom.settings import FROM_ADDRESS, RETRY_WAITS, START_COMMAND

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


def recipient_problems(to: str) -> list[str]:
    # [] when this address may receive email; used by send and by mailroom guard
    if is_allowed_recipient(to):
        return []
    return ["Refusing to send to " + to + ": only @example.com or @resend.dev."]


def send_problems(url: str, to: str) -> list[str]:
    # [] when this email may be sent
    problems: list[str] = []
    if not is_localhost(url):
        problems = problems + ["Refusing to send: RESEND_API_URL must be localhost, not " + url + "."]
    problems = problems + recipient_problems(to)
    return problems


def post_email(url: str, key: str, body: dict[str, str]) -> httpx.Response:
    # POST /emails creates (sends) one email
    return httpx.post(url + "/emails", json=body, headers=auth_header(key))


def get_email(url: str, key: str, email_id: str) -> httpx.Response:
    # GET /emails/<id> reads one email back
    return httpx.get(url + "/emails/" + email_id, headers=auth_header(key))


class MailServer:
    # sends the plan's emails over one async client, waiting the latency before each request
    def __init__(self, client: httpx.AsyncClient, url: str, key: str, latency: float, issue: str) -> None:
        self.client = client
        self.url = url
        self.key = key
        self.latency = latency
        # the issue's name, for each email's idempotency key
        self.issue = issue

    async def send(self, email: dict[str, str]) -> Sent:
        # the latency stands in for the internet: the practice server answers at once
        await asyncio.sleep(self.latency)
        body = {"from": FROM_ADDRESS, "to": email["to"], "subject": email["subject"], "text": email["text"]}
        headers = auth_header(self.key)
        # the same key on a retry (or a second run) means the server sends this email only once
        headers["Idempotency-Key"] = idempotency_key(self.issue, email["to"])
        try:
            response = await self.client.post(self.url + "/emails", json=body, headers=headers)
        except httpx.ConnectError:
            return Sent(email["to"], NO_ANSWER, "no connection")
        if response.status_code == 200:
            return Sent(email["to"], 200, response.json()["id"])
        # 422: the email is wrong; 409: its key was already used for a different email
        if response.status_code == 422 or response.status_code == 409:
            return Sent(email["to"], response.status_code, response.json()["message"])
        return Sent(email["to"], response.status_code, response.text)


async def send_plan(
    url: str, key: str, latency: float, emails: list[dict[str, str]], at_once: int, issue: str, timeout: float
) -> list[Sent]:
    # one client for the whole run; each email is retried only when it can succeed later
    async with httpx.AsyncClient() as client:
        server = MailServer(client, url, key, latency, issue)
        sender = RetryingSender(server.send, RETRY_WAITS, asyncio.sleep, timeout)
        return await send_all(emails, sender.send, at_once)


# Each failure is handled on purpose. A 4xx other than 429 is never retried: the same request would fail again.


def refused_message(status_code: int, server_message: str) -> str:
    # 422: the server refused the email; show its own message
    return "The server refused the email (" + str(status_code) + "): " + server_message + "."


def unknown_id_message(email_id: str) -> str:
    # 404 on GET /emails/<id>
    return "The server has no email with id " + email_id + "."


def not_running_message(url: str) -> str:
    # no connection at all
    return "Cannot reach " + url + ": the practice server is not running. Start it with: " + START_COMMAND
