import pytest

from slack_service.config import ConfigError, load_config


VALID_ENV = {
    "SLACK_BOT_TOKEN": "xoxb-test-bot-token",
    "SLACK_APP_TOKEN": "xapp-test-app-token",
    "SLACK_DEFAULT_CHANNEL_ID": "C0123456789",
}


def test_load_config_returns_required_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in VALID_ENV.items():
        monkeypatch.setenv(key, value)

    config = load_config(load_env_file=False)

    assert config.bot_token == VALID_ENV["SLACK_BOT_TOKEN"]
    assert config.app_token == VALID_ENV["SLACK_APP_TOKEN"]
    assert config.default_channel_id == VALID_ENV["SLACK_DEFAULT_CHANNEL_ID"]


@pytest.mark.parametrize(
    "missing_key",
    ["SLACK_BOT_TOKEN", "SLACK_APP_TOKEN", "SLACK_DEFAULT_CHANNEL_ID"],
)
def test_load_config_raises_when_required_variable_missing(
    monkeypatch: pytest.MonkeyPatch, missing_key: str
) -> None:
    for key, value in VALID_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv(missing_key, raising=False)

    with pytest.raises(ConfigError, match=missing_key) as exc_info:
        load_config(load_env_file=False)

    error_text = str(exc_info.value)
    assert VALID_ENV["SLACK_BOT_TOKEN"] not in error_text
    assert VALID_ENV["SLACK_APP_TOKEN"] not in error_text


def test_load_config_treats_blank_values_as_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key, value in VALID_ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("SLACK_BOT_TOKEN", "   ")

    with pytest.raises(ConfigError, match="SLACK_BOT_TOKEN"):
        load_config(load_env_file=False)
