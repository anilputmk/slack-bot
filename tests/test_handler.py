from slack_service.service.app import handle_incoming_message


class FakeSlackClient:
    def __init__(self) -> None:
        self.posts: list[dict[str, str]] = []

    def chat_postMessage(self, **kwargs: str) -> dict[str, object]:
        self.posts.append(kwargs)
        return {"ok": True}


class NullLogger:
    def info(self, message: str, *args: object) -> None:
        return None


BOT_USER_ID = "UBOT123"


def test_human_message_is_echoed_in_new_thread() -> None:
    client = FakeSlackClient()
    event = {
        "channel": "C0123456789",
        "user": "UHUMAN",
        "text": "hello",
        "ts": "1717171717.123456",
    }

    handle_incoming_message(
        event, client=client, bot_user_id=BOT_USER_ID, logger=NullLogger()
    )

    assert client.posts == [
        {
            "channel": "C0123456789",
            "thread_ts": "1717171717.123456",
            "text": "Echo: hello",
        }
    ]


def test_human_thread_reply_is_echoed_in_same_thread() -> None:
    client = FakeSlackClient()
    event = {
        "channel": "C0123456789",
        "user": "UHUMAN",
        "text": "follow up",
        "ts": "1717171717.999999",
        "thread_ts": "1717171717.123456",
    }

    handle_incoming_message(
        event, client=client, bot_user_id=BOT_USER_ID, logger=NullLogger()
    )

    assert client.posts[0]["thread_ts"] == "1717171717.123456"
    assert client.posts[0]["text"] == "Echo: follow up"


def test_bot_echo_is_not_processed() -> None:
    client = FakeSlackClient()
    event = {
        "channel": "C0123456789",
        "bot_id": "B123",
        "subtype": "bot_message",
        "text": "Echo: hello",
        "ts": "1717171717.222222",
    }

    handle_incoming_message(
        event, client=client, bot_user_id=BOT_USER_ID, logger=NullLogger()
    )

    assert client.posts == []
