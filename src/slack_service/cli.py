from __future__ import annotations

import argparse
import logging

from slack_sdk import WebClient

from slack_service.config import ConfigError, load_config
from slack_service.service.runner import run_service
from slack_service.utils.messaging import post_message, reply_in_thread


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="slack_service",
        description="Local Slack Socket Mode service",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("run", help="Connect with Socket Mode and echo messages")

    post_parser = subparsers.add_parser("post", help="Post a top-level channel message")
    post_parser.add_argument("--channel", required=True)
    post_parser.add_argument("--text", required=True)

    reply_parser = subparsers.add_parser("reply", help="Reply in an existing thread")
    reply_parser.add_argument("--channel", required=True)
    reply_parser.add_argument("--thread-ts", required=True)
    reply_parser.add_argument("--text", required=True)

    parser.set_defaults(command="run")
    return parser


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    args = build_parser().parse_args(argv)
    command = args.command or "run"

    try:
        if command == "run":
            run_service()
            return

        config = load_config()
        client = WebClient(token=config.bot_token)

        if command == "post":
            post_message(client, channel_id=args.channel, text=args.text)
            return

        if command == "reply":
            reply_in_thread(
                client,
                channel_id=args.channel,
                thread_ts=args.thread_ts,
                text=args.text,
            )
            return
    except ConfigError as exc:
        raise SystemExit(str(exc)) from exc

    raise SystemExit(f"Unknown command: {command}")
