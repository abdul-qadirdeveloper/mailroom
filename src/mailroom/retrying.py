import asyncio
from collections.abc import Awaitable, Callable

from mailroom.sending import Sent

# Trying a send again, safely. Like sending.py, this module knows nothing about httpx:
# it is handed the function that tries one email, and the function that waits.

# the status of a try that got no answer at all (no connection, or no answer in time)
NO_ANSWER = 0


def issue_name(path: str) -> str:
    # "issues/issue-01.md" or "issues\\issue-01.md" -> "issue-01"
    name = path
    for separator in ["/", "\\"]:
        parts = name.split(separator)
        name = parts[len(parts) - 1]
    return name.split(".")[0]


def idempotency_key(issue: str, to: str) -> str:
    # the same issue to the same reader always has the same key, so the server sends it once
    return issue + "/" + to


def can_succeed_later(status_code: int) -> bool:
    # no answer, too many requests (429) or a server error (5xx); never any other 4xx
    return status_code == NO_ANSWER or status_code == 429 or status_code >= 500


def with_tries(sent: Sent, tries: int) -> Sent:
    # says how many tries an email took, when it took more than one
    if tries == 1:
        return sent
    if sent.status_code == 200 or not can_succeed_later(sent.status_code):
        return Sent(sent.to, sent.status_code, sent.detail + " (after " + str(tries) + " tries)")
    return Sent(sent.to, sent.status_code, sent.detail + " (gave up after " + str(tries) + " tries)")


class RetryingSender:
    # tries one email, and tries again after each wait in waits while the failure can succeed later
    def __init__(
        self,
        send_one: Callable[[dict[str, str]], Awaitable[Sent]],
        waits: list[float],
        wait: Callable[[float], Awaitable[None]],
        timeout: float,
    ) -> None:
        self.send_one = send_one
        self.waits = waits
        self.wait = wait
        self.timeout = timeout

    async def try_once(self, email: dict[str, str]) -> Sent:
        # a try that takes longer than the timeout is stopped and counts as no answer
        try:
            async with asyncio.timeout(self.timeout):
                return await self.send_one(email)
        except TimeoutError:
            return Sent(email["to"], NO_ANSWER, "no answer within " + str(self.timeout) + " seconds")

    async def send(self, email: dict[str, str]) -> Sent:
        sent = await self.try_once(email)
        tries = 1
        for seconds in self.waits:
            if not can_succeed_later(sent.status_code):
                return with_tries(sent, tries)
            await self.wait(seconds)
            sent = await self.try_once(email)
            tries = tries + 1
        return with_tries(sent, tries)
