from __future__ import annotations

import logging
from typing import Any, Mapping, Protocol

from slack_bolt import App

from slack_service.utils.filters import resolve_thread_ts, should_ignore_message
from slack_service.utils.messaging import SlackChatClient, reply_in_thread

ECHO_PREFIX = "Echo: "


class Logger(Protocol):
    def info(self, message: str, *args: object) -> None: ...


def echo_text(original: str) -> str:
    return f"{ECHO_PREFIX}{original}"


def handle_incoming_message(
    event: Mapping[str, Any],
    *,
    client: SlackChatClient,
    bot_user_id: str,
    logger: Logger,
) -> None:
    if should_ignore_message(event, bot_user_id=bot_user_id):
        logger.info("Ignoring bot or system message")
        return

    channel_id = str(event["channel"])
    thread_ts = resolve_thread_ts(event)
    text = echo_text(str(event.get("text") or ""))
    logger.info("Echoing human message in channel %s thread %s", channel_id, thread_ts)
    reply_in_thread(
        client,
        channel_id=channel_id,
        thread_ts=thread_ts,
        text=text,
    )


def create_app(bot_token: str, bot_user_id: str) -> App:
    app = App(token=bot_token)

    @app.event("message")
    def on_message(event: dict[str, Any], client: Any, logger: logging.Logger) -> None:
        handle_incoming_message(
            event,
            client=client,
            bot_user_id=bot_user_id,
            logger=logger,
        )

    return app
