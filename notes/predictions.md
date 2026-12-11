# Predictions

## About the newsletter

- My newsletter name is "First Alpha Launch".
- It is for people over 40 age.
- It encourages using our mobile App YoYo40+.

## First Check

There are 24 subscribers in total, 8 in each group.

## Tests First

I expect at least one test per behavior.

## Subject Line Check

Rule 1 in `docs/email-rules.md`: an issue starts with a line `Subject: ...` of 50 characters or fewer.
I count only the text after `Subject: ` (the label itself is not counted).

| # | Subject line in the issue | Characters | What the check should say |
|---|---------------------------|-----------:|---------------------------|
| 1 | `Subject: 10 calm minutes, every day. YoYo40+ is here` (from issue-01) | 43 | `OK: subject is 43 characters` |
| 2 | `Subject: ` (nothing after it) | 0 | `Problem: subject is empty` |
| 3 | `Subject: Your 10-minute walk plan is ready, starting today.` | 50 | `OK: subject is 50 characters` |
| 4 | `Subject: Your 10-minute walk plan is ready, starting today!!` | 51 | `Problem: subject is 51 characters, the limit is 50` |
| 5 | No `Subject:` line at all (the issue starts with `Preview: ...`) | none | `Problem: no Subject line` |
| 6 | `Subject: Your 10-minute walk plan is ready, starting today.` with a hidden `\r` at the end (Windows line ending) | 50 after `strip()` | `OK: subject is 50 characters` |


## Rules 2 to 5 (suggested cases, waiting for my OK)

Claude suggested these. I decide every case and every answer before any test is written.
Each check works like `check_subject`: it returns a list of problems, `[]` when the issue is fine.
"Fine" below means the check returns `[]`.

### Rule 2: Preview line

`Preview: ...` is the second line, 90 characters or fewer. Only the text after `Preview: ` is counted.

| # | Preview line in the issue | Characters | What the check should say |
|---|---------------------------|-----------:|---------------------------|
| 1 | `Preview: 10 minutes a day to support staying strong, active and on your own two feet.` (from issue-01) | 76 | fine |
| 2 | `Preview: 10 minutes a day to support staying strong, active and on your own two feet, from today on.` | 91 | `Problem: preview is 91 characters, the limit is 90` |

### Rule 3: Greeting

The issue greets the reader with `{{first_name}}` (two curly braces on each side).

| # | Greeting line in the issue | What the check should say |
|---|----------------------------|---------------------------|
| 1 | `Hi {{first_name}},` (from issue-01) | fine |
| 2 | `Hi {first_name},` (only one brace on each side, a typo) | `Problem: no {{first_name}} greeting` |

### Rule 4: Exactly one main link

A link is written as `[Button text](https://...)`.

| # | Links in the issue | What the check should say |
|---|--------------------|---------------------------|
| 1 | Only `[Download YoYo40+](https://yoyo40plus.example/app)` (from issue-01) | fine |
| 2 | `[Download YoYo40+](https://yoyo40plus.example/app)` and, further down, `[Read the guide](https://yoyo40plus.example/guide)` | `Problem: found 2 links, need exactly 1` |

### Rule 5: Footer

The issue ends with a line that starts `You're getting this because` and a line that contains `Unsubscribe: {{unsubscribe_url}}`.

| # | Footer in the issue | What the check should say |
|---|---------------------|---------------------------|
| 1 | issue-01 as it is now: `You're getting this because ...` on one line, then `Unsubscribe: {{unsubscribe_url}}` on the last line | fine |
| 2 | `You're getting this because you joined the YoYo40+ waitlist.` and no `Unsubscribe:` anywhere | `Problem: no Unsubscribe line` |
| 3 | `Unsubscribe: {{unsubscribe_url}}` is there, but no line starts `You're getting this because` | `Problem: no "You're getting this because" line` |
| 4 | Both footer lines are missing | `["Problem: no \"You're getting this because\" line", "Problem: no Unsubscribe line"]` (footer order) |
| 5 | `Thanks! You're getting this because you joined.` (not at the start of the line), plus the Unsubscribe line | `Problem: no "You're getting this because" line` |

### Two problems at once

One check runs all five rules and returns every problem it finds, in rule order.

| # | Issue | What the check should say |
|---|-------|---------------------------|
| 1 | issue-01, but the subject is `Your 10-minute walk plan is ready, starting today!!` (51) and the `Unsubscribe:` part is removed | `["Problem: subject is 51 characters, the limit is 50", "Problem: no Unsubscribe line"]` |

## Characters a reader sees versus len()

Text: `👍🏽 Thanks for joining`

| What | Count | Why |
|------|-------|-----|
| Characters a reader sees | 20 | 👍🏽 looks like one character, then a space, then `Thanks for joining` (18) |
| Python `len()` | 21 | 👍🏽 is two code points, thumbs up (U+1F44D) plus a skin-tone modifier (U+1F3FD), so `len()` counts it as 2 |

Checked by running `len()`: it printed 21.

## Moving the code into modules (prediction, nothing moved yet)

All the code is in one file, `src/mailroom/__init__.py` (165 lines). The checks sit at the bottom, after the counting and the dates.

### The move I am predicting for (my plan to confirm)

One file per job, inside `src/mailroom/`:

| New module | What moves into it |
|------------|--------------------|
| `subscribers.py` | `read_subscribers`, `count_total`, `count_in_group`, `count_joined_since` |
| `dates.py` | `next_send` |
| `checks.py` | `check_subject`, `check_preview`, `check_greeting`, `check_link`, `check_footer`, `check_issue` |
| `__init__.py` (stays) | `main`, `read_run_date`, `GROUPS` (the entry point `mailroom:main` in `pyproject.toml` points here) |

### What every test file depends on

Every test file starts with `from mailroom import <name>`. That line looks for the name at the top level of `src/mailroom/__init__.py`. It does not look inside `checks.py` or the other new files. If the name is not at the top level of `__init__.py`, the test file cannot even load.

There are 27 tests in 10 files.

### Prediction

`main` still needs some of the moved functions, so `__init__.py` has to import them back from the new files. Any name `__init__.py` imports sits at its top level again, so `from mailroom import ...` finds it. What breaks depends on which names `main` uses:

| Test file | Imports | Used by `main`? | Breaks? |
|-----------|---------|-----------------|---------|
| `test_counts.py` (4) | `read_subscribers`, `count_total`, `count_in_group` | yes | no |
| `test_joined_since.py` (1) | `read_subscribers`, `count_joined_since` | yes | no |
| `test_next_send.py` (2) | `next_send` | yes | no |
| `test_check_issue.py` (1) | `check_issue` | yes | no |
| `test_main.py` (1) | `main` | stays in `__init__.py` | no |
| `test_check_subject.py` (7) | `check_subject` | no, only `check_issue` calls it | **yes** |
| `test_check_preview.py` (2) | `check_preview` | no | **yes** |
| `test_check_greeting.py` (2) | `check_greeting` | no | **yes** |
| `test_check_link.py` (2) | `check_link` | no | **yes** |
| `test_check_footer.py` (5) | `check_footer` | no | **yes** |

**Five files break, holding 18 tests.** They break because their import line cannot find the name, not because a check gives a wrong answer. The error is an `ImportError` (cannot import name `check_subject` from `mailroom`).

How it will look: pytest loads every test file before it runs any test. When a file cannot load, pytest stops with `Interrupted: 5 errors during collection`. So **none of the 27 tests run**, not even the 9 that would pass.

### What will not break, and why

- **Reading `data/subscribers.csv`.** `read_subscribers` uses the path `data/subscribers.csv`. That path starts from the folder you run the command in (the project folder), not from where the `.py` file sits. Moving the function to `subscribers.py` does not change it.
- **Any expected answer.** Moving code changes where a function lives, not what it returns.

### A break the tests will not catch

`test_main.py` runs `main()` without a command, so it only reaches the `Hello from mailroom!` line. If `__init__.py` forgets to import, say, `check_issue`, every test still passes. The error (`NameError: name 'check_issue' is not defined`) shows up only when someone runs `uv run mailroom check issues/issue-01.md`. After the move, run all three commands by hand too.

### Two ways to fix the 18, my choice

1. Change the import line in the five test files to `from mailroom.checks import check_subject` (and so on). This edits tests, but only the import line, not any expected answer.
2. Leave the tests alone and also import the five single checks in `__init__.py`, even though `main` does not use them.

### What happened

The move I chose was different: `main` went into its own `commands.py` too, and `__init__.py` kept only a comment. So nothing was left at the top level of `__init__.py`, and **all 10 files** failed with `ImportError` (`Interrupted: 10 errors during collection`), not 5. The reason was the one predicted: the import line, not a wrong answer. I used fix 1 (only the import lines changed), and all 27 passed.

## Printing a subscriber (prediction, nothing built yet)

`subscriber` is one instance of a `Subscriber` class, made with `@dataclass(frozen=True)` (lesson 14.2), one field per column in `data/subscribers.csv`.

### Prediction

`print(subscriber)` will show the class name and the instance's field values, for example for the first row:

`Subscriber(first_name='Ayesha', last_name='Khan', email='ayesha.khan@example.com', group='health-curious', joined_on='2026-09-14', consent='waitlist form')`

A plain class with only `__init__` (lesson 14.3) would not show the fields, only something like `<mailroom.subscribers.Subscriber object at 0x...>`.

## Checking subscriber rows with a model (prediction, nothing built yet)

A model (lesson 14.4) checks each field's shape before a row becomes a subscriber.

### Prediction

A model checks each field's shape: an email address looks like one, the group is one of three names, the date is a real date, consent is not empty. 3 of the 8 rows it will accept.

It will accept Maria, Hana and Ines, and will reject:

1. Omar, because no email and not from existing groups.
2. Lena, because of no consent.
3. Kofi and Sara, because not from existing groups.
4. Tom, because of joined date, which is in future.

## Which rule lives inside the model (prediction, nothing built yet)

The problem. Two accepted rows are wrong for us: Sara's address is real-looking but not ours, and Tom joined after the run date.

### Prediction

No email address should be real, therefore, it should live inside the model, whereas joining date after run date is the one that is measured while running the loader.

## Stop everything or report and carry on (prediction, nothing built yet)

The problem. In step 3 one bad date stopped everything. A real list has thousands of rows, and the person fixing them wants every problem at once, with its row.

### Prediction

| Problem | Sort |
| --- | --- |
| no file | stop everything |
| wrong columns | stop everything |
| a bad date in one row | report and carry on |
| a Gmail address | report and carry on |
| an issue with two links | report and carry on |

## What would go out, in a file (prediction, nothing built yet)

The problem. Before anything is sent, you want to see exactly what would go out, in a file both people and programs can read. JSON has no dates. How will the run date look in the file? And what should fill {{company_address}} and {{unsubscribe_url}}?

### Prediction

a parameter will say the run that otherwise date of the day when ran, will be used.

company address will be same for all customers, and therefore, will be provided once explicitly either via some company settings etc

## What the server sends back for a good email (prediction, nothing built yet)

The problem. Time to send, to the practice server on your own computer. It speaks the same REST API as the real email service. What will the server send back for a good email: which status code, and what in the body?

### Prediction

status code = 200 and success in the body.

## When a request fails (prediction, nothing built yet)

The problem. A request can fail in different ways, and each needs a different answer. The practice server never checks the key, so a wrong key works there. The real service answers 401. Predict the status code for: no subject, an id that does not exist, and the server switched off.

### Prediction

| Case | Prediction |
| --- | --- |
| No subject | 422 validation error from the API |
| Id doesn't exists | 404 |
| server off | connection error |

## How long the sends take (prediction, nothing built yet)

The problem. Real servers take time, and the program waits for each answer. The practice server answers at once, so Mailroom gets --latency, a wait before each request that stands in for the internet. With 0.3 seconds per request, how long for 24 emails one by one? And five at a time?

### Prediction

| Case | Prediction |
| --- | --- |
| 24 emails one by one | 7.2 seconds for 24 emails one by one. |
| 24 emails, five at a time | if 5 at a time,  1.5 seconds. |

## What the email SDK does for you (prediction, nothing built yet)

The problem. The email company publishes a Python library, an SDK. What does it do for you, and what does it leave to you? If the server does not answer, will the SDK try again? How long will it wait?

### Prediction

| Question | Prediction |
| --- | --- |
| If the server does not answer, will the SDK try again? | if the server doesn't answer SDK will not retry. |
| How long will it wait? | it will wait by default 5-30 seconds. |

## Which files the report command touches (prediction, nothing built yet)

The problem. Committing straight to main means nobody looks before a change lands. A pull request is a change offered for review. Which files will the new report command touch? Write the list.

### Prediction

I am not sure.

## What the tests, the type checker and a person catch (prediction, nothing built yet)

The problem. "Done" is a claim. A reviewer wants proof: the tests ran, the types are clean, the real issue still passes.

For the new rule below, what would the tests catch, what would the type checker catch, and what only a person?

```
rule, tests first: the preview must not repeat the subject. Open the pull request with the template filled in with the real outputs.
```

### Prediction

tests catches if implementation is working and test cases are passing, type checker catches all input types are as per signature, and a person checks, PR contains what is described in PR description (changes, why, evidence).

## Will GitHub let you merge it (prediction, nothing built yet)

The problem. Evidence pasted by hand can be skipped. Checks that GitHub runs cannot.

You will open a pull request that only gives the issue a 56-character subject. Will GitHub let you merge it?

* a workflow that runs the tests, the types and the issue checks

### Prediction

a workflow which is triggered by github, that runs the tests and the types and the issue checks will not let me merge, until all are passed. this is what forced check by github via workflow, and it will protect the main branch.

## Which AGENTS.md rules no test can catch (prediction, nothing built yet)

The problem. Checks catch what can be tested. A reviewer catches the rest, if it knows your rules.

Which of your AGENTS.md rules can no test catch?

### Prediction

reviewer catches the issues, which are not covered by test cases, for example , architecture issues, one module per job rule, a pull request really showing its evidance etc

## Which files could do real harm if they were wrong (prediction, nothing built yet)

The problem. An issue's wording is low risk. The sending code can email the wrong people. They should not need the same approval.

You decide first. Which files in Mailroom could do real harm if they were wrong?

### Prediction

files that contains the real business logic.

## Why an http:// link gets through, and whose call it is (prediction, nothing built yet)

The problem. Something bad will get merged one day. You need a clean way back, and a test so it never happens again.

The checks will let a new issue with an http:// link through. Why? And when you add the https rule, an older test may disagree with it. Whose call is that?

### Prediction

to test locally, don't know who's call is that.

## What the send-guard hook must read from a tool call (prediction, nothing built yet)

The problem. In the Email Studio, the send-guard hook had its own copy of the recipient rule. Mailroom has the same rule, tested. One copy is better than two.

A hook sends a tool call as JSON. What must the guard read from it?

### Prediction

a success message.
