import asyncio

from mailroom.retrying import RetryingSender, idempotency_key, issue_name
from mailroom.sending import Sent

# My expected answers for retrying a send:
# retry only after no connection (status 0), a timeout, a 429 or a 5xx; never another 4xx;
# at most 3 tries, waiting 0.5 then 1 second between them; 5 seconds per try in the real run.
# An email that needed more than one try says "(after N tries)", one that never got through
# says "(gave up after 3 tries)". Every email has an idempotency key: issue name / recipient.
# These tests never call the server and never really wait: the sends and the wait are fakes.

EMAIL = {"to": "ayesha.khan@example.com", "subject": "Hello", "text": "Hi"}

# the tests' own time limit per try; a "slow" answer takes far longer than this
TEST_TIMEOUT = 0.05


class FakeServer:
    # answers each try with the next answer in its list: a status code, or "slow" (no answer in time)
    def __init__(self, answers: list[int | str]) -> None:
        self.answers = answers
        self.calls = 0

    async def send(self, email: dict[str, str]) -> Sent:
        answer = self.answers[self.calls]
        self.calls = self.calls + 1
        if answer == "slow":
            await asyncio.sleep(1)
            return Sent(email["to"], 200, "too-late")
        if answer == 200:
            return Sent(email["to"], 200, "id-1")
        if answer == 0:
            return Sent(email["to"], 0, "no connection")
        return Sent(email["to"], int(answer), "server says no")


class FakeWait:
    # remembers how long it was asked to wait, and returns at once
    def __init__(self) -> None:
        self.waited: list[float] = []

    async def wait(self, seconds: float) -> None:
        self.waited = self.waited + [seconds]


def send_with(server: FakeServer, wait: FakeWait) -> Sent:
    sender = RetryingSender(server.send, [0.5, 1.0], wait.wait, TEST_TIMEOUT)
    return asyncio.run(sender.send(EMAIL))


def test_key_is_issue_name_and_recipient() -> None:
    assert idempotency_key("issue-01", "ayesha.khan@example.com") == "issue-01/ayesha.khan@example.com"


def test_issue_name_is_the_file_name_without_md() -> None:
    assert issue_name("issues/issue-01.md") == "issue-01"


def test_issue_name_works_with_windows_paths() -> None:
    assert issue_name("issues\\issue-01.md") == "issue-01"


def test_200_first_time_is_tried_once_and_says_nothing_more() -> None:
    server = FakeServer([200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 1
    assert sent == Sent("ayesha.khan@example.com", 200, "id-1")


def test_503_then_200_is_sent_after_2_tries() -> None:
    server = FakeServer([503, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 2
    assert sent == Sent("ayesha.khan@example.com", 200, "id-1 (after 2 tries)")


def test_429_then_200_is_sent_after_2_tries() -> None:
    server = FakeServer([429, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 2
    assert sent == Sent("ayesha.khan@example.com", 200, "id-1 (after 2 tries)")


def test_no_connection_then_200_is_sent_after_2_tries() -> None:
    server = FakeServer([0, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 2
    assert sent == Sent("ayesha.khan@example.com", 200, "id-1 (after 2 tries)")


def test_timeout_then_200_is_sent_after_2_tries() -> None:
    server = FakeServer(["slow", 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 2
    assert sent == Sent("ayesha.khan@example.com", 200, "id-1 (after 2 tries)")


def test_422_is_tried_once() -> None:
    server = FakeServer([422, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 1
    assert wait.waited == []
    assert sent == Sent("ayesha.khan@example.com", 422, "server says no")


def test_409_is_tried_once() -> None:
    server = FakeServer([409, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 1
    assert sent == Sent("ayesha.khan@example.com", 409, "server says no")


def test_three_503s_give_up_after_3_tries() -> None:
    server = FakeServer([503, 503, 503, 200])
    wait = FakeWait()
    sent = send_with(server, wait)
    assert server.calls == 3
    assert sent == Sent("ayesha.khan@example.com", 503, "server says no (gave up after 3 tries)")


def test_waits_are_half_a_second_then_one_second() -> None:
    server = FakeServer([503, 503, 503])
    wait = FakeWait()
    send_with(server, wait)
    assert wait.waited == [0.5, 1.0]
