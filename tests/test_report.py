import json
from datetime import date

from mailroom.report import make_sent, parse_sent, report_lines, sent_json
from mailroom.sending import Sent
from mailroom.subscribers import Subscriber, import_subscribers, read_file

# My expected answers for `mailroom report`: send writes outbox/sent.json with each email's
# id, recipient, group and status, and the report prints how many each group got (status 200
# only), then "No failures." or every failure. These tests never call the server: the send
# results are made up here, like the ones send_all hands back.


def all_subscribers() -> list[Subscriber]:
    return import_subscribers(read_file("data/subscribers.csv"), date(2026, 12, 7)).subscribers


def good_sends(subscribers: list[Subscriber]) -> list[Sent]:
    # every email answered 200 with an id, in the plan's order
    results: list[Sent] = []
    n = 1
    for subscriber in subscribers:
        results = results + [Sent(subscriber.email, 200, "id-" + str(n))]
        n = n + 1
    return results


def test_sent_json_holds_id_recipient_group_and_status_for_every_email() -> None:
    subscribers = all_subscribers()
    entries = json.loads(sent_json(make_sent(good_sends(subscribers), subscribers)))
    assert len(entries) == 24
    assert entries[0] == {
        "id": "id-1",
        "to": "ayesha.khan@example.com",
        "group": "health-curious",
        "status": 200,
        "message": "",
    }


def test_report_after_a_send_to_all_24_says_8_per_group_and_no_failures() -> None:
    subscribers = all_subscribers()
    text = sent_json(make_sent(good_sends(subscribers), subscribers))
    assert report_lines(parse_sent(text)) == [
        "health-curious: 8",
        "casual-movers: 8",
        "daily-exercisers: 8",
        "No failures.",
    ]


def test_report_lists_each_failure_with_its_status_and_message() -> None:
    subscribers = all_subscribers()
    results = good_sends(subscribers)
    # Ayesha (health-curious) refused, Tom (casual-movers) never answered
    results[0] = Sent("ayesha.khan@example.com", 422, "The subject is missing")
    results[1] = Sent("tom.becker@example.com", 0, "no connection (gave up after 3 tries)")
    text = sent_json(make_sent(results, subscribers))
    assert report_lines(parse_sent(text)) == [
        "health-curious: 7",
        "casual-movers: 7",
        "daily-exercisers: 8",
        "Failures:",
        "  ayesha.khan@example.com: 422 The subject is missing",
        "  tom.becker@example.com: 0 no connection (gave up after 3 tries)",
    ]
