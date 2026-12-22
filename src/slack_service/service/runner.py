from __future__ import annotations

import logging

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient

from slack_service.config import SlackConfig, load_config
from slack_service.service.app import create_app
from slack_service.utils.messaging import post_message

STARTUP_PING_TEXT = "Slack socket service is online."
logger = logging.getLogger(__name__)


def resolve_bot_user_id(bot_token: str) -> str:
    auth = WebClient(token=bot_token).auth_test()
    user_id = auth.get("user_id")
    if not user_id:
        raise RuntimeError("Slack auth.test did not return a bot user_id")
    return str(user_id)


def post_startup_ping(client: WebClient, channel_id: str) -> None:
    post_message(client, channel_id=channel_id, text=STARTUP_PING_TEXT)
    logger.info("Posted startup ping to channel %s", channel_id)


def build_runtime(config: SlackConfig) -> tuple[App, str]:
    bot_user_id = resolve_bot_user_id(config.bot_token)
    app = create_app(config.bot_token, bot_user_id)
    return app, bot_user_id


def run_service() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    config = load_config()
    app, bot_user_id = build_runtime(config)
    post_startup_ping(app.client, config.default_channel_id)
    logger.info("Starting Socket Mode as bot user %s", bot_user_id)
    SocketModeHandler(app, config.app_token).start()
