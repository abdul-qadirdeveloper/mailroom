from mailroom.mail_server import not_running_message, refused_message, unknown_id_message

# My expected answers when a request to the practice server fails. Each status is handled on
# purpose and a 4xx is never retried:
# - 422 on send shows the server's own message (exit 1),
# - 404 when reading back says the id is unknown (exit 1),
# - no connection says the practice server is not running and how to start it (exit 2).


def test_422_shows_the_servers_message() -> None:
    assert refused_message(422, "Missing required field: subject") == (
        "The server refused the email (422): Missing required field: subject."
    )


def test_404_says_the_id_is_unknown() -> None:
    assert unknown_id_message("abc123") == "The server has no email with id abc123."


def test_no_connection_says_not_running_and_how_to_start_it() -> None:
    assert not_running_message("http://localhost:4000") == (
        "Cannot reach http://localhost:4000: the practice server is not running. "
        "Start it with: npx emulate@0.12.3 start --service resend"
    )
