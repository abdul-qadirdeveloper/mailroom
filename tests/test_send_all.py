import asyncio

from mailroom.sending import Sent, make_groups, send_all

# My expected answers for `mailroom send <issue> --run-date 2026-12-07 --latency 0.3 [--at-once 5]`:
# the whole plan is sent, at most N at a time (one by one without --at-once), and the results
# come back in the plan's order. These tests never call the server: send_all is handed a fake
# send that only waits a moment and counts how many sends are running at the same time.


def plan_emails(how_many: int) -> list[dict[str, str]]:
    emails: list[dict[str, str]] = []
    n = 1
    while n <= how_many:
        emails = emails + [{"to": "reader" + str(n) + "@example.com", "subject": "Hello", "text": "Hi"}]
        n = n + 1
    return emails


class FakeServer:
    # stands in for the mail server: waits a moment, counts, and never sends anything
    def __init__(self) -> None:
        self.running = 0
        self.most_at_once = 0
        self.calls = 0
        self.sent: list[str] = []

    async def send(self, email: dict[str, str]) -> Sent:
        self.calls = self.calls + 1
        self.running = self.running + 1
        if self.running > self.most_at_once:
            self.most_at_once = self.running
        # later calls wait less, so inside a group they finish before earlier ones
        await asyncio.sleep(0.001 * (30 - self.calls))
        self.running = self.running - 1
        self.sent = self.sent + [email["to"]]
        return Sent(email["to"], 200, "id-" + email["to"])


def test_24_emails_in_groups_of_5_are_5_5_5_5_4() -> None:
    sizes: list[int] = []
    for group in make_groups(plan_emails(24), 5):
        sizes = sizes + [len(group)]
    assert sizes == [5, 5, 5, 5, 4]


def test_one_by_one_never_runs_two_at_once() -> None:
    server = FakeServer()
    asyncio.run(send_all(plan_emails(24), server.send, 1))
    assert server.most_at_once == 1


def test_five_at_once_never_runs_more_than_five() -> None:
    server = FakeServer()
    asyncio.run(send_all(plan_emails(24), server.send, 5))
    assert server.most_at_once <= 5


def test_five_at_once_really_runs_five_together() -> None:
    server = FakeServer()
    asyncio.run(send_all(plan_emails(24), server.send, 5))
    assert server.most_at_once == 5


def test_every_email_is_sent_once() -> None:
    server = FakeServer()
    asyncio.run(send_all(plan_emails(24), server.send, 5))
    assert sorted(server.sent) == sorted([email["to"] for email in plan_emails(24)])


def test_results_come_back_in_the_plans_order() -> None:
    server = FakeServer()
    results = asyncio.run(send_all(plan_emails(24), server.send, 5))
    # the sends finished out of order...
    assert server.sent != [email["to"] for email in plan_emails(24)]
    # ...but the results are in the plan's order
    assert [result.to for result in results] == [email["to"] for email in plan_emails(24)]
