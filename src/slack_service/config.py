from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

REQUIRED_VARIABLES = (
    "SLACK_BOT_TOKEN",
    "SLACK_APP_TOKEN",
    "SLACK_DEFAULT_CHANNEL_ID",
)


class ConfigError(ValueError):
    """Raised when required Slack configuration is missing."""


@dataclass(frozen=True)
class SlackConfig:
    bot_token: str
    app_token: str
    default_channel_id: str


def load_config(*, load_env_file: bool = True) -> SlackConfig:
    if load_env_file:
        load_dotenv()

    values: dict[str, str] = {}
    missing: list[str] = []
    for name in REQUIRED_VARIABLES:
        value = os.environ.get(name, "").strip()
        if not value:
            missing.append(name)
        else:
            values[name] = value

    if missing:
        raise ConfigError(
            "Missing required environment variables: " + ", ".join(missing)
        )

    return SlackConfig(
        bot_token=values["SLACK_BOT_TOKEN"],
        app_token=values["SLACK_APP_TOKEN"],
        default_channel_id=values["SLACK_DEFAULT_CHANNEL_ID"],
    )
