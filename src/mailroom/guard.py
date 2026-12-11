import json

from mailroom.mail_server import recipient_problems

# Checking a Claude Code hook's tool call before it runs (mailroom guard).
# The tool names are the exact names Email Studio's hook sees.
SEND_EMAIL = "mcp__resend__send-email"
SEND_BATCH = "mcp__resend__send-batch-emails"


def addresses(value: object) -> list[str]:
    # to, cc and bcc may be one text ("a@example.com, b@example.com") or a list of texts
    found: list[str] = []
    if isinstance(value, str):
        for part in value.split(","):
            if part.strip() != "":
                found = found + [part.strip()]
    if isinstance(value, list):
        for item in value:
            found = found + addresses(item)
    return found


def email_addresses(email: object) -> list[str]:
    # every to, cc and bcc address of one email
    if not isinstance(email, dict):
        return []
    return addresses(email.get("to")) + addresses(email.get("cc")) + addresses(email.get("bcc"))


def guard_problems(text: str) -> list[str]:
    # [] when the tool call may go ahead (exit 0); otherwise one line per reason (exit 2)
    try:
        call = json.loads(text)
    except ValueError:
        return ["Could not read the tool call as JSON, so it was blocked to be safe."]
    if not isinstance(call, dict):
        return ["Could not read the tool call as JSON, so it was blocked to be safe."]
    tool_name = call.get("tool_name")
    tool_input = call.get("tool_input")
    if tool_name != SEND_EMAIL and tool_name != SEND_BATCH:
        return []

    found: list[str] = []
    if tool_name == SEND_EMAIL:
        found = email_addresses(tool_input)
    if tool_name == SEND_BATCH and isinstance(tool_input, dict):
        emails = tool_input.get("emails")
        if isinstance(emails, list):
            for email in emails:
                found = found + email_addresses(email)

    if found == []:
        return ["No recipient address found, so the call was blocked to be safe."]
    problems: list[str] = []
    for to in found:
        problems = problems + recipient_problems(to)
    return problems
