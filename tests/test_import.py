from pathlib import Path

from mailroom.subscribers import import_results

# My expected answers (from notes/predictions.md): which rows of data/new-signups.csv
# the subscriber model accepts. [] means accepted; any problem means rejected.


def read_results() -> dict[str, list[str]]:
    return import_results(Path("data/new-signups.csv").read_text(encoding="utf-8"))


def test_maria_is_accepted() -> None:
    assert read_results()["Maria Lopez"] == [], "expected Maria to be accepted"


def test_hana_is_accepted() -> None:
    assert read_results()["Hana Sato"] == [], "expected Hana to be accepted"


def test_ines_is_accepted() -> None:
    assert read_results()["Ines Costa"] == [], "expected Ines to be accepted"


def test_omar_is_rejected_no_email_and_unknown_group() -> None:
    assert read_results()["Omar Farooq"] != [], "expected Omar to be rejected"


def test_lena_is_rejected_no_consent() -> None:
    assert read_results()["Lena Weber"] != [], "expected Lena to be rejected"


def test_kofi_is_rejected_unknown_group() -> None:
    assert read_results()["Kofi Mensah"] != [], "expected Kofi to be rejected"


def test_sara_is_rejected_unknown_group() -> None:
    assert read_results()["Sara Ali"] != [], "expected Sara to be rejected"


def test_tom_is_rejected_joined_in_the_future() -> None:
    assert read_results()["Tom Lee"] != [], "expected Tom to be rejected"
