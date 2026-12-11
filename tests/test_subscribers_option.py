from mailroom.commands import read_subscribers_path
from mailroom.subscribers import cannot_read_message, count_total, parse_subscribers, read_file

# --subscribers <file> on the commands that read subscribers (subscribers and send)


def test_subscribers_option_names_the_file() -> None:
    args = ["mailroom", "subscribers", "--subscribers", "data/three-subscribers.csv"]
    assert read_subscribers_path(args) == "data/three-subscribers.csv"


def test_without_the_option_the_usual_file_is_read() -> None:
    assert read_subscribers_path(["mailroom", "subscribers"]) == "data/subscribers.csv"


def test_a_file_with_three_good_rows_counts_three() -> None:
    assert count_total(parse_subscribers(read_file("data/three-subscribers.csv"))) == 3


def test_a_missing_file_is_one_sentence() -> None:
    assert cannot_read_message("data/missing.csv") == "Cannot read data/missing.csv: no such file."
