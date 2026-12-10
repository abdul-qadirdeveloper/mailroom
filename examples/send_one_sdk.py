# The same send as `mailroom send-one`, written with the Resend SDK.
# An example to read next to the httpx version in commands.py, not part of the mailroom command.
# Run it with: uv run python examples/send_one_sdk.py
import os
import sys

import resend
from resend.exceptions import ResendError

from mailroom.checks import check_issue
from mailroom.issue import read_issue
from mailroom.mail_server import email_body, not_running_message, send_problems
from mailroom.settings import DEFAULT_API_KEY, DEFAULT_API_URL

ISSUE = "issues/issue-01.md"
TO = "delivered@resend.dev"

# the issue is checked first: a failing issue is not sent
issue = read_issue(ISSUE)
problems = check_issue(issue)
if problems != []:
    for problem in problems:
        print(problem)
    print("Not sent.")
    sys.exit(1)

# our edge, same as send-one: address and key from the environment, localhost only
url = os.environ.get("RESEND_API_URL", DEFAULT_API_URL)
key = os.environ.get("RESEND_API_KEY", DEFAULT_API_KEY)
refusals = send_problems(url, TO)
if refusals != []:
    for refusal in refusals:
        print(refusal)
    sys.exit(2)

# the SDK read RESEND_API_URL once, when it was imported, and without it points at the real service;
# so it gets our checked address here, after the guards
resend.api_url = url
resend.api_key = key

body = email_body(issue, TO)
try:
    sent = resend.Emails.send({"from": body["from"], "to": body["to"], "subject": body["subject"], "text": body["text"]})
except ResendError as error:
    # the SDK turns "server not running" into code 500 with error_type "HttpClientError"
    if error.error_type == "HttpClientError":
        print(not_running_message(url))
        sys.exit(2)
    print("The server refused the email (" + str(error.code) + "): " + error.message + ".")
    sys.exit(1)
print("Id:", sent["id"])

# read the email back to see what the server did with it
try:
    check = resend.Emails.get(sent["id"])
except ResendError as error:
    print("Could not read the email back (" + str(error.code) + "): " + error.message + ".")
    sys.exit(1)
print("Email last event:", check["last_event"])
sys.exit(0)
