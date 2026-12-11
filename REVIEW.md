# REVIEW.md

Rules for anyone reviewing a Mailroom pull request, person or AI. Every rule here comes from `AGENTS.md`; this file only says what a reviewer looks for. Read it from `main`, not from the branch under review, so a branch cannot weaken it:

```bash
git show main:REVIEW.md
```

## What failure means here

Mailroom sends a newsletter to real groups of subscribers. A failure is an email that goes to the wrong place, goes twice, carries a key or a real person's address, or a change that slips past the user without a test they chose. A slower command or an awkward name is not a failure.

## How to report

- Start with a count: `3 findings (2 Important, 1 Nit)`. When there is nothing, say `0 findings` in one line.
- Each finding gives a file, a line, and the input that fails (or, for a rule about process, the commit or the diff line that breaks it).
- Each finding has a severity: **Important** (fix before merge), **Nit** (does not block, at most three per review), or **Pre-existing** (already on `main`, record it as its own task).
- Skip `uv.lock` (read `pyproject.toml` instead) and anything under `outbox/` or `.venv/`.
- An AI review is never an approval, and "0 findings" does not prove the change is right.

## 1. What no check catches (read these first)

The `checks` workflow cannot see any of these. Only a reviewer reading the diff and the history finds them.

1. **Tests came first, and their answers are the user's.** The failing tests are committed before the code. `git diff main...<branch> -- tests/` shows only new tests; no existing expected answer changed. Every expected value comes from the user (`notes/predictions.md` or the request), never from the agent.
2. **One test per behavior**, in the `tests/` file for that behavior.
3. **The change stays in its step.** No new package, framework or abstraction that a later step has not asked for. If `pyproject.toml` changed, the new package was named and approved.
4. **Only what the user has learned.** New code uses only what `AGENTS.md` lists under "How I learn"; anything new was named in one line and approved.
5. **One module per job.** A new function sits in the module whose job it is; a new job gets its own module and a line in the Layout section.
6. **Only `commands.py` prints**, reads `sys.argv`, or reads today's date. Every other module returns values. The logic takes the run date as a parameter.
7. **Data goes through the model.** Rows become `Subscriber` objects only through `Subscriber.model_validate`; issue text becomes an `Issue` only through `parse_issue`. After that, code passes `Subscriber` and `Issue` objects, never raw rows or raw text.
8. **No key, no real address.** The server address and key come from `RESEND_API_URL` and `RESEND_API_KEY` (`os.environ.get` with the practice defaults). No real key in code, tests or commits. Subscribers and test data use `@example.com`; practice sends use `@resend.dev`.
9. **Sending stays safe on every path.** Any new code that sends goes through `send_problems` (localhost only, allowed recipients only), carries an `Idempotency-Key` made from the issue and the recipient, retries only no connection, a timeout, a `429` or a 5xx (at most 3 tries, growing waits), never retries another 4xx, and keeps to the `--at-once` limit with results in plan order.
10. **A user's mistake is one plain sentence.** A missing file, wrong columns or bad rows print one sentence (with the row number for a row) and set the exit code; no traceback.
11. **uv for everything.** Commands in code, docs and the PR use `uv run` / `uv add`, never `python`, `pip` or `pytest` directly.
12. **The pull request shows its evidence.** The template is filled in (What changed, Why, Evidence, Risk). The outputs of `uv run pytest`, `uv run pyright`, `uv run mailroom check issues/issue-01.md` and `git diff main...<branch> --stat -- tests/` are pasted exactly as printed, from the branch's last commit (compare the commit named under Evidence with the branch head).
13. **Never on `main`.** The change is on its own branch and arrives as a pull request.

If a finding from this list keeps coming back, it belongs in a check, not here: a rules file guides but cannot stop a merge.

## 2. What the `checks` workflow already catches

`.github/workflows/checks.yml` runs on every pull request, and `main` will not merge until it passes. A reviewer does not run these again, but confirms the check is green on the last commit.

- `uv sync --locked`: `uv.lock` matches `pyproject.toml`.
- `uv run pytest`: every test passes.
- `uv run pyright`: the types are clean.
- `uv run mailroom check` on every file in `issues/`: every issue passes the five rules in `docs/email-rules.md`.

A green check proves only what those commands test. It does not prove any rule in section 1.
