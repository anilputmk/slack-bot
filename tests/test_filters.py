from slack_service.utils.filters import resolve_thread_ts, should_ignore_message

BOT_USER_ID = "UBOT123"


def test_human_top_level_message_is_processed() -> None:
    event = {
        "type": "message",
        "channel": "C0123456789",
        "user": "UHUMAN",
        "text": "hello",
        "ts": "1717171717.123456",
        "channel_type": "channel",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is False
    assert resolve_thread_ts(event) == "1717171717.123456"


def test_human_private_channel_message_is_processed() -> None:
    event = {
        "type": "message",
        "channel": "G0123456789",
        "user": "UHUMAN",
        "text": "hello private",
        "ts": "1717171717.123456",
        "channel_type": "group",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is False


def test_human_thread_reply_reuses_parent_thread_ts() -> None:
    event = {
        "type": "message",
        "channel": "C0123456789",
        "user": "UHUMAN",
        "text": "follow up",
        "ts": "1717171717.999999",
        "thread_ts": "1717171717.123456",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is False
    assert resolve_thread_ts(event) == "1717171717.123456"


def test_bot_id_message_is_ignored() -> None:
    event = {
        "type": "message",
        "channel": "C0123456789",
        "bot_id": "B123",
        "text": "Echo: hello",
        "ts": "1717171717.222222",
        "subtype": "bot_message",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is True


def test_own_bot_user_message_is_ignored() -> None:
    event = {
        "type": "message",
        "channel": "C0123456789",
        "user": BOT_USER_ID,
        "text": "startup ping",
        "ts": "1717171717.333333",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is True


def test_message_changed_subtype_is_ignored() -> None:
    event = {
        "type": "message",
        "subtype": "message_changed",
        "channel": "C0123456789",
        "hidden": True,
        "ts": "1717171717.444444",
    }

    assert should_ignore_message(event, bot_user_id=BOT_USER_ID) is True
