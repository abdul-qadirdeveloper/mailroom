import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Sent:
    # what happened to one email of the plan
    to: str
    status_code: int
    # the email's id when the status is 200, otherwise the server's message
    detail: str


def make_groups(emails: list[dict[str, str]], at_once: int) -> list[list[dict[str, str]]]:
    # 24 emails, 5 at once: groups of 5, 5, 5, 5 and 4, in the plan's order
    groups: list[list[dict[str, str]]] = []
    group: list[dict[str, str]] = []
    for email in emails:
        group = group + [email]
        if len(group) == at_once:
            groups = groups + [group]
            group = []
    if group != []:
        groups = groups + [group]
    return groups


async def send_all(
    emails: list[dict[str, str]],
    send_one: Callable[[dict[str, str]], Awaitable[Sent]],
    at_once: int,
) -> list[Sent]:
    # send_one is the function that sends one email; tests hand in a fake one.
    # Each group is sent at the same time, and the next group starts when it is done,
    # so never more than at_once run together. gather keeps the plan's order.
    results: list[Sent] = []
    for group in make_groups(emails, at_once):
        group_results = await asyncio.gather(*[send_one(email) for email in group])
        results = results + list(group_results)
    return results
