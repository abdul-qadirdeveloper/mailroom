from mailroom.issue import Issue


def check_subject(issue: Issue) -> list[str]:
    # there must be a "Subject: ..." first line with 50 characters or fewer after the label
    if issue.subject is None:
        return ["Problem: no Subject line"]
    if issue.subject == "":
        return ["Problem: subject is empty"]
    if len(issue.subject) > 50:
        return ["Problem: subject is " + str(len(issue.subject)) + " characters, the limit is 50"]
    return []


def check_preview(issue: Issue) -> list[str]:
    # there must be a "Preview: ..." second line with 90 characters or fewer after the label
    if issue.preview is None:
        return ["Problem: no Preview line"]
    if len(issue.preview) > 90:
        return ["Problem: preview is " + str(len(issue.preview)) + " characters, the limit is 90"]
    # the preview must not repeat the subject: capitals do not matter,
    # and a preview that starts with the whole subject repeats it;
    # a missing or empty subject is rule 1's problem, not a repeat
    if issue.subject and issue.preview.lower().startswith(issue.subject.lower()):
        return ["Problem: preview repeats the subject"]
    return []


def check_greeting(issue: Issue) -> list[str]:
    # the reader must be greeted with {{first_name}}
    if "{{first_name}}" in issue.body:
        return []
    return ["Problem: no {{first_name}} greeting"]


def check_link(issue: Issue) -> list[str]:
    # there must be exactly one link written as [Button text](https://...);
    # an http:// link is a problem of its own, after the count problem
    problems: list[str] = []
    if len(issue.links) != 1:
        problems = problems + ["Problem: found " + str(len(issue.links)) + " links, need exactly 1"]
    for link in issue.links:
        if link.startswith("http://"):
            problems = problems + ["Problem: link " + link + " is not https"]
    return problems


def check_footer(issue: Issue) -> list[str]:
    # some line must start "You're getting this because",
    # and some line must contain "Unsubscribe: {{unsubscribe_url}}"
    problems: list[str] = []
    has_getting_line = False
    for line in issue.body.split("\n"):
        if line.strip().startswith("You're getting this because"):
            has_getting_line = True
    if not has_getting_line:
        problems = problems + ["Problem: no \"You're getting this because\" line"]
    if "Unsubscribe: {{unsubscribe_url}}" not in issue.body:
        problems = problems + ["Problem: no Unsubscribe line"]
    return problems


def check_issue(issue: Issue) -> list[str]:
    # run every rule, in rule order, and keep every problem
    return (
        check_subject(issue)
        + check_preview(issue)
        + check_greeting(issue)
        + check_link(issue)
        + check_footer(issue)
    )
