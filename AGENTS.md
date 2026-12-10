# AGENTS.md

Everything an AI coding agent (Claude Code, Codex, Cursor, and others) needs to know to work on this project. `CLAUDE.md` only points here, so keep this file as the single source of truth.

## What this is

Mailroom is a command-line tool for one newsletter: **First Alpha Launch**. It reads the subscribers, checks an issue, and sends it to a practice mail server.

It grows one step at a time, and each step brings in exactly one new idea, only when the project needs it. The planned steps are:

1. Read the subscribers (and count them).
2. Check an issue before it goes out.
3. Send the issue to a practice mail server.
4. Move Mailroom into the user's existing Email Studio, where its emails are checked with code.

Current state: step 1 is done. `uv run mailroom subscribers` prints the total and one line per group. Dates are added too: `subscribers --since-days 30` and `next-send` (first Monday of next month), both with an optional `--run-date YYYY-MM-DD`. The code is a package in `src/mailroom/`, one module per job (see Layout). The old `checks.py` asserts are now pytest tests, one test per behavior, grouped by behavior in `tests/test_counts.py`, `tests/test_joined_since.py` and `tests/test_next_send.py`; run them with `uv run pytest`.

Step 2 is done too: `uv run mailroom check <issue file>` checks an issue against the five rules in `docs/email-rules.md` (`check_subject`, `check_preview`, `check_greeting`, `check_link` and `check_footer`, all run in rule order by `check_issue`). It prints every problem on its own line and exits 1, or prints `OK` and exits 0. Each check returns a list of problem messages, `[]` when the issue is fine. Length means what Python's `len()` counts (code points), not what a reader sees: `👍🏽 Thanks for joining` is 21, not 20, because 👍🏽 is a thumbs up plus a skin-tone modifier (my decision, proved by `test_emoji_with_skin_tone_counts_as_two_characters`). The cases live in `notes/predictions.md` and the tests in `tests/test_check_*.py`.

`Subscriber` is now a Pydantic model (the schema): an email ending in `@example.com` (`Field(pattern=r"@example\.com$")`), one of our three groups (`Group`, a `Literal`), a real `YYYY-MM-DD` date, and consent that is not empty. A join date after the run date is refused by the loader (`import_results(text, run_date)`), not the model, because the model sees only the row and the run date is known only when the import runs; a join date on the run date is accepted. `uv run mailroom import <file> [--run-date YYYY-MM-DD]` prints each row as accepted, or rejected with one reason line per broken rule. The cases are `data/new-signups.csv` and `tests/test_import.py`.

## Rules

- Use uv for everything: running, testing, adding packages. Never call `python`, `pip` or `pytest` directly.
- Never use a real person's email address. Use `@example.com` addresses for subscribers and test data, and `@resend.dev` addresses for practice sends.
- Commit and push after every step.
- Keep changes scoped to the current step. Don't add dependencies, frameworks, or abstractions that a later step hasn't asked for yet.
- Make every change directly in the user's laptop folder `D:\Claude\FDE102\mailroom`.
- Behaviors first. I give the expected answers, you write them as pytest tests (one test per behavior, in the `tests/` file for that behavior), show them failing, then write the code that makes them pass.
- I decide the test cases and their answers. Never change an expected answer to make a test pass.
- Never read today's date inside the logic. Pass the run date in as a parameter. Only the command line may read today's date (as the default when `--run-date` is not given).
- One module per job. A new function goes in the module whose job it belongs to; a new job gets its own module.
- Data from outside goes through the model before any code uses it. Rows from a file become `Subscriber` objects only through `Subscriber.model_validate`; nothing reads a raw row after that.
- Pass `Subscriber` and `Issue` objects around, never raw rows or raw text. Raw text is turned into objects once, where it enters the program (`parse_subscribers`, `parse_issue`).
- Only the commands module (`commands.py`) prints. Every other module returns values and never calls `print`.
- When something breaks, show me the full error (the whole traceback, exactly as printed) before changing anything.

## How I learn

- I am new to Python. I have completed up to **14.5** of the course: chapter 13 at https://agentfactory.panaversity.org/building-ai-workers/programming-fundamentals/, and now chapter 14 (Structuring Programs in the AI Era: Objects, Data and Async) at https://agentfactory.panaversity.org/building-ai-workers/structuring-programs/overview/ (update this number as I move on).
- Write only with what I have learned. If something new would really help, stop and tell me its name in one line. I decide.
- When the code uses something new, show me that piece first and ask me to predict what it does. Stay quiet while I guess. Then run it. Explain a line only when I ask.

### What I have learned (lessons 13.1 to 14.5)

- 13.1: values, strings, lists with positions from 0, variables, `print`, predicting before running.
- 13.2: the workbench: tests, the type checker (Pyright, strict mode), linters (ruff), `uv run python file.py`, `uv run pyright`; Git basics (status, diff, log, add, commit, switch -c).
- 13.3: the value kinds `str`, `int`, `float`, `bool`, `None`; type labels like `cents: int`; `#` comments; `+` on text and numbers; `int(...)` to convert text; `ValueError` and `TypeError`; money in whole cents.
- 13.4: `if` / `else`, `==` and comparisons, indentation blocks, `for` loops over a list, filtering inside a loop, a one-line list comprehension filter.
- 13.5: `and`, `or`, `not`; empty values (`""`, `None`, `0`) and the `0` trap; `while` loops and the line that changes their condition.
- 13.6: `def`, parameters with type labels, return types (`-> int`, `-> str`), `return`, pure functions, `assert` with a message.
- 13.7: lists and dictionaries (`dict[str, str]`), keys and values, records, `KeyError`, `.get(key, default)`, `IndexError`, `sorted()` with `key=` and `reverse=True`, CSV rows as records.
- 13.8: text from a file: splitting text into lines with `split("\n")` and into values with `split(",")`, then indexing like `parts[2]`; line endings (`\n`, and the hidden `\r` Windows adds); a leftover `\r` breaks matches (`"open\r"` is not `"open"`); `strip()` to clean both ends; values read from a file are still text. Recognize only (not taught in depth): `Path("...").read_text(encoding="utf-8")` to read a whole file into a string.
- 13.9: dates: comparing dates as ISO text (`YYYY-MM-DD`) and why other formats like `3/10/2027` compare wrongly; `date` (a calendar day) versus `datetime` (a moment that can shift with time zones); `from datetime import date, timedelta`; `date.fromisoformat("2027-01-25")`; adding days with `date + timedelta(days=45)`; month-end, year-end and leap-year rollover; doing date math with calendar days or UTC, not local time.
- 13.10: reading an error: a Python traceback is read from the bottom up; the last line is the error kind (a word ending in `Error`) and its message, the failing line is just above it with `line N` and a row of `^` under the failing part, and the oldest call is at the top; skip `<frozen runpy>` lines; examples `KeyError: 'terms'` and `IndexError`; telling the line that made a bad value from the line it was handed to. Recognize only (not taught in depth): Node/TypeScript stack traces (`at` lines, `node:internal` frames, `throw new Error(...)`).
- 13.11: tests first, the TDG (Test-Driven Generation) loop: I decide the cases and expected answers, the agent writes them as tests, they run and fail, the agent writes the code, they run again and pass; tests as the specification, one required behavior per test; a new test must fail for the right reason (the code is missing, not a typo in the test); I own every expected value and read every test against my list; the agent never edits tests to make them pass (check with `git diff <commit> -- tests/` showing nothing); commit the failing tests first so history shows tests came before code; passing is evidence for the chosen inputs, not proof, so pick cases like a month end, a year end, a leap day and an input that must fail. Recognize only (not taught in depth): pytest as the test runner, named tests, `with pytest.raises(...)` to check a call raises an error, TypeScript `test("name", () => {...})` and `assert.equal` / `assert.throws`.
- 13.12: judgment (no new Python syntax): a function signature as a contract (`list[str]`, `bool`); turning a vague goal into rules written as input and output examples; reading a rule as a sentence to catch bugs like `>=` that includes the boundary value; red-teaming inputs (empty file, zero amount, missing column, text where a number belongs), e.g. `int("")` raises `ValueError`; asking "what input would break this?" and deciding which answers become tests; if a piece is hard to test it does too much, so split it, and if you cannot write a test for it, it is not specified yet; reading the diff before every commit (did a test change, was a package added, is its name real); checking lightly versus reading every line (private data, money movement, long code).
- 14.1: modules and packages: a module is one file with one job; one file uses code from another by importing it; in Python any name at the top level of a file (outside functions) can be imported, and a local file is imported by its name without `.py`; a package is a name no project file has (like `pydantic`), and some (like `datetime`) come with Python; reading an import graph: edges first (where data comes in from outside), then foundations (files many others import), plus entry points and dead code; vetting a package before adding it (is the spelling exact, is it a real well-known package, is it needed at all); dependencies, lock files (`uv.lock`) and installing from the lock (`uv sync`). Recognize only (not taught in depth): TypeScript `export` and `./` imports, `node:` names, `package.json`, `package-lock.json`, `npm ci`.
- 14.2: types you write down: the type checker reads the code before it runs and never sees file contents, and type labels are not checked at run time; a record type with `from dataclasses import dataclass` and `@dataclass(frozen=True)` over a class that only lists fields (`frozen=True` means a record cannot be changed once made), built like `Invoice(number="INV-8305", due_date=None)` and read with `inv.number`; `str | None` for text or nothing; `from typing import Literal` and `Terms = Literal["Net 15", "Net 30"]` for a type that allows only exact values, so the checker refuses `days("Net 10")`; `dict[Terms, int]`; a type guard `def is_terms(text: str) -> TypeGuard[Terms]:` (from `typing`) that checks raw text so the checker trusts a true answer; `cast(Terms, ...)` makes the checker trust a value without checking it, so a bad value still fails at run time (a `KeyError`); the rule: write the allowed values into the types, check raw text once where it enters the program, then let the checker check every line after that. Recognize only (not taught in depth): TypeScript `type X = {...}`, `string | null`, literal unions, `Record<K, V>`, `text is Terms`, `as Terms`.
- 14.3: classes and objects: a `class` is a blueprint and each object built from it holds its own data; fields, a constructor `def __init__(self, number: str, cents: int) -> None:` that fills them with `self.number = number`, and methods like `def needs_second_approver(self) -> bool:` where `self` is the object the method was called on; building an object with `Invoice("INV-8301", 482500)` (Python has no `new`) and calling `first.needs_second_approver()`; a leading underscore (`self._by_id`) marks a field as private, for the class's own methods only; `f"Unknown vendor {vendor_id}"` is text that holds a value; composition (a class holds another object as a field, `book.vendors.name("V005")`) over inheritance (`class InvoiceBook(VendorDirectory)`), asking whether "is a kind of" is really true before accepting inheritance; reading a class you did not write by its fields and the one-sentence job of each method. Recognize only (not taught in depth): TypeScript `class`, `constructor`, `this`, `new`, `#private` fields, `extends`, template literals.
- 14.4: data models and schemas: a schema is a written description of valid data (fields, their types, their allowed values) that checks a record and answers yes (the checked data) or no (what is wrong); a data model is the trusted, typed record it hands back, and writing both in one place means they cannot disagree; the package Pydantic (`from pydantic import BaseModel, Field, ValidationError`), where a model is a class whose fields are the rules, `class InvoiceModel(BaseModel):` with `number: str` and `amount_cents: int = Field(ge=0)` (`ge=0` means greater than or equal to 0); `InvoiceModel.model_validate({"number": "INV-8301", "amount_cents": 482500})` checks one record and returns an object of that class (read with `invoice.number`), or refuses a bad one with a `ValidationError`; validate at the edge, every place data enters the program (file, API, form, another program), then use only what the schema hands back. Recognize only (not taught in depth): the `try:` / `except ValidationError:` lines in the example (14.6 teaches them), TypeScript Zod (`import * as z from "zod"`, `z.object({...})`, `z.int(...).min(0, ...)`, `safeParse` and `result.success` / `result.data`, `z.infer<typeof InvoiceSchema>`).
- 14.5: what a schema holds and what it lets through: a schema checks shape, one record at a time, not meaning; five kinds of rule: a pattern (`number: str = Field(pattern=r"^INV-\d+$")`), a real date (`invoice_date: date`, refusing `2026-13-02` and February 30), one of a fixed set (`terms: Terms`, the `Literal` type of 14.2), a whole number zero or more (`amount_cents: int = Field(ge=0)`, refusing `-23450` and `4825.5`), and may be empty (`due_date: date | None`); reading a schema by checking each comment against its rule, and for a pattern you cannot read, asking for three values it accepts and three it refuses; a refused record gives one problem per broken rule, naming the field (`amount_cents Input should be greater than or equal to 0`); limits: a schema cannot see other data (it cannot tell vendor `V099` is unknown) or catch a right-shaped wrong value (`48250` instead of `482500`), so those need code after the schema, your own totals, and tests; coercion: by default Pydantic turns the text `"482500"` (even with spaces around it) into the number `482500` but refuses a blank or non-numeric text, so ask what happens to a blank and to spaces before the schema sees them; a schema can be exported as JSON Schema, a standard plain-text form other programs read (the amount rule becomes `integer` with `minimum` 0). Recognize only (not taught in depth): the pattern language inside `r"^INV-\d+$"` (regular expressions), exporting JSON Schema (chapter 17 uses it), TypeScript Zod (`z.string().regex(...)`, `z.iso.date(...)`, `.nullable()`, `z.enum(...)`, `z.int(...).min(0, ...)`) and `Number("")` being 0.

Also met in this project (step 1, subscriber counts): `from mailroom import ...` to use functions from another file, and `sys.argv` for the words typed after the command. Dates step: `date - timedelta(...)`, `date.today()` (command line only), `.month` and `.weekday()` (0 is Monday). Tests step: plain pytest test functions (`def test_...() -> None:` holding an `assert`), run with `uv run pytest`. Issue-check step: `"text" in other_text` to find text inside text, `+` to join two lists, and `sys.exit(0)` / `sys.exit(1)` to set the exit code (the program stops on that line). Import step: Pydantic as a project package, `Field(pattern="@")` and `Field(min_length=1)`, and `try` / `except ValidationError as error:` with `error.errors()` to collect each problem. Email and run-date step: a regular expression in `Field(pattern=r"@example\.com$")` (ends in @example.com), an approved new piece.

Not learned yet, so each one is "something new": `pathlib` / `Path` / `read_text` beyond recognizing the one line, `open()` and `with`, the `csv` module, `try` / `except` and `raise` (13.10 only reads errors, 13.11 only shows `pytest.raises`, and 14.4 only shows `try` / `except ValidationError` in an example; none teaches handling or raising them; the import step uses `try` / `except ValidationError` as an approved new piece, 14.6 teaches it), Pydantic beyond the 14.4 and 14.5 pieces (`BaseModel`, `Field(ge=...)`, `Field(pattern=...)`, `date` and `date | None` fields, a `Literal` field, `model_validate`, `ValidationError`; other `Field` rules and validators are not learned, beyond `min_length`, an approved new piece in the import step), regular expressions (the pattern language inside `Field(pattern=...)`), exporting JSON Schema, `pytest.raises` beyond recognizing it (13.11 only shows it), `-> None` beyond test functions, `main` and `__init__`, `break` / `continue`, default parameter values, docstrings, inheritance beyond reading the one line (14.3 says to prefer composition; 14.4's `class InvoiceModel(BaseModel)` is the same one-line pattern). The starter code already uses `-> None`, `import` and a pytest test function; treat them as new the first time they matter.

## Commands

The project uses [uv](https://docs.astral.sh/uv/) and Python 3.14 (pinned in `.python-version`).

```bash
uv sync                                   # create .venv and install dependencies
uv run mailroom subscribers               # run the CLI (entry point: mailroom.commands:main)
uv run mailroom next-send --run-date 2026-11-20
uv run mailroom check issues/issue-01.md  # prints OK (exit 0) or each problem (exit 1)
uv run mailroom import data/new-signups.csv --run-date 2026-12-10  # each row: accepted, or rejected with reasons
uv run pytest                             # run all tests
uv run pytest tests/test_main.py::test_main_prints_greeting   # run one test
uv add <pkg>                              # add a runtime dependency
uv add --dev <pkg>                        # add a dev-only dependency
```

No type checker, linter or formatter is configured yet.

## Layout

- `src/mailroom/` is the package (src layout, built with `uv_build`), one module per job:
  - `subscribers.py`: reading and counting subscribers (`Group`, `GROUPS`, the `Subscriber` Pydantic model, `split_rows`, `parse_subscribers`, `import_results` and `read_import` returning each row's problems, `read_subscribers` returning `list[Subscriber]`, `count_total`, `count_in_group`, `count_joined_since`).
  - `dates.py`: the next send date (`next_send`).
  - `issue.py`: the `Issue` class (`subject` and `preview`, `None` when the line is missing; `body`; `links`; `personalize(first_name)`), `parse_issue` and `read_issue` returning an `Issue`.
  - `checks.py`: the five rules (`check_subject`, `check_preview`, `check_greeting`, `check_link`, `check_footer`) and `check_issue`, each taking an `Issue`.
  - `commands.py`: the command line (`main`, `read_run_date`). The only module that prints or reads `sys.argv` and today's date.
  - `__init__.py`: only a comment listing the modules.
- The `mailroom` console script in `pyproject.toml` points at `mailroom.commands:main`.
- `tests/` holds pytest tests. They import from the module that holds the function, like `from mailroom.checks import check_subject`. Pydantic is the only runtime dependency; pytest is the only dev dependency.
- `uv.lock` is committed; update it through `uv add` / `uv sync`, not by hand.
- `.venv` is not shared between machines; run `uv sync` to create it.

## Where the code lives

- The user's laptop (Windows): `D:\Claude\FDE102\mailroom`, next to `D:\Claude\FDE102\my-email-studio` (the Email Studio for step 4).
- GitHub (public): https://github.com/abdul-qadirdeveloper/mailroom, branch `main`. The laptop folder tracks `origin/main`.
