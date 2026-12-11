import json

from mailroom.guard import guard_problems

# mailroom guard reads a Claude Code hook's tool call (JSON text) and returns its problems:
# [] means exit 0 (the call may go ahead), any problem means exit 2 (the call is blocked).
# The tool names are the exact names Email Studio's hook sees.

SEND = "mcp__resend__send-email"
BATCH = "mcp__resend__send-batch-emails"


def call(tool_name: str, tool_input: object) -> str:
    return json.dumps({"tool_name": tool_name, "tool_input": tool_input})


def test_gmail_address_is_refused_with_a_reason() -> None:
    assert guard_problems(call(SEND, {"to": "sara.ali@gmail.com"})) == [
        "Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev."
    ]


def test_resend_dev_address_is_allowed() -> None:
    assert guard_problems(call(SEND, {"to": "delivered@resend.dev"})) == []


def test_another_tool_is_not_checked() -> None:
    assert guard_problems(call("mcp__resend__list-emails", {"to": "sara.ali@gmail.com"})) == []


def test_bad_cc_is_refused() -> None:
    problems = guard_problems(call(SEND, {"to": "delivered@resend.dev", "cc": "sara.ali@gmail.com"}))
    assert problems == ["Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev."]


def test_bad_bcc_is_refused() -> None:
    problems = guard_problems(call(SEND, {"to": "delivered@resend.dev", "bcc": "sara.ali@gmail.com"}))
    assert problems == ["Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev."]


def test_to_as_a_list_is_checked_address_by_address() -> None:
    problems = guard_problems(call(SEND, {"to": ["delivered@resend.dev", "sara.ali@gmail.com"]}))
    assert problems == ["Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev."]


def test_batch_with_one_bad_email_is_refused() -> None:
    emails = [{"to": "delivered@resend.dev"}, {"to": "sara.ali@gmail.com"}]
    problems = guard_problems(call(BATCH, {"emails": emails}))
    assert problems == ["Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev."]


def test_two_bad_addresses_give_two_reasons() -> None:
    problems = guard_problems(call(SEND, {"to": "sara.ali@gmail.com", "cc": "omar@yahoo.com"}))
    assert problems == [
        "Refusing to send to sara.ali@gmail.com: only @example.com or @resend.dev.",
        "Refusing to send to omar@yahoo.com: only @example.com or @resend.dev.",
    ]


def test_send_with_no_addresses_is_blocked() -> None:
    assert guard_problems(call(SEND, {"subject": "Hello"})) == [
        "No recipient address found, so the call was blocked to be safe."
    ]


def test_text_that_is_not_json_is_blocked() -> None:
    assert guard_problems("not json") == [
        "Could not read the tool call as JSON, so it was blocked to be safe."
    ]
