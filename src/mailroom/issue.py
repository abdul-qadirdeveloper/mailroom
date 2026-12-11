from pathlib import Path


class Issue:
    def __init__(self, subject: str | None, preview: str | None, body: str, links: list[str]) -> None:
        # None means the line is missing; the checks report it
        self.subject = subject
        self.preview = preview
        # everything after the Subject and Preview lines
        self.body = body
        # the address inside every [Button text](https://...) in the body
        self.links = links

    def personalize(self, first_name: str) -> str:
        # the whole issue as text, with first_name where {{first_name}} was
        text = ""
        if self.subject is not None:
            text = text + "Subject: " + self.subject + "\n"
        if self.preview is not None:
            text = text + "Preview: " + self.preview + "\n"
        text = text + self.body
        return text.replace("{{first_name}}", first_name)


def parse_issue(text: str) -> Issue:
    # the raw text is read once, here, and turned into an Issue
    lines = text.split("\n")
    subject = None
    preview = None
    start = 0  # the first line of the body
    if lines[0].strip().startswith("Subject:"):
        subject = lines[0].strip().split("Subject:")[1].strip()
        start = 1
        if len(lines) > 1 and lines[1].strip().startswith("Preview:"):
            preview = lines[1].strip().split("Preview:")[1].strip()
            start = 2

    body = ""
    links: list[str] = []
    i = start
    while i < len(lines):
        line = lines[i]
        body = body + line
        if i < len(lines) - 1:
            body = body + "\n"
        if "](https://" in line or "](http://" in line:
            # [Download YoYo40+](https://yoyo40plus.example/app) -> https://yoyo40plus.example/app
            # an http:// link is kept too, so check_link can report it
            links = links + [line.split("](")[1].split(")")[0]]
        i = i + 1
    return Issue(subject, preview, body, links)


def read_issue(path: str) -> Issue:
    return parse_issue(Path(path).read_text(encoding="utf-8"))
