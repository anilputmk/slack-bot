from slack_service.cli import build_parser


def test_cli_defaults_to_run_command() -> None:
    parser = build_parser()
    args = parser.parse_args([])
    assert args.command == "run"


def test_cli_parses_post_command() -> None:
    parser = build_parser()
    args = parser.parse_args(["post", "--channel", "C0123456789", "--text", "hello"])
    assert args.command == "post"
    assert args.channel == "C0123456789"
    assert args.text == "hello"


def test_cli_parses_reply_command() -> None:
    parser = build_parser()
    args = parser.parse_args(
        [
            "reply",
            "--channel",
            "C0123456789",
            "--thread-ts",
            "1717171717.123456",
            "--text",
            "threaded reply",
        ]
    )
    assert args.command == "reply"
    assert args.thread_ts == "1717171717.123456"
