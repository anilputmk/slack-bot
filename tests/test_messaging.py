from slack_service.utils.messaging import post_message, reply_in_thread


class FakeSlackClient:
    def __init__(self) -> None:
        self.posts: list[dict[str, str]] = []

    def chat_postMessage(self, **kwargs: str) -> dict[str, object]:
        self.posts.append(kwargs)
        return {"ok": True, "channel": kwargs["channel"], "ts": "1717171717.000100"}


def test_post_message_sends_top_level_channel_message() -> None:
    client = FakeSlackClient()

    result = post_message(client, channel_id="C0123456789", text="hello from cli")

    assert result["ok"] is True
    assert client.posts == [{"channel": "C0123456789", "text": "hello from cli"}]
    assert "thread_ts" not in client.posts[0]


def test_reply_in_thread_includes_parent_thread_ts() -> None:
    client = FakeSlackClient()

    reply_in_thread(
        client,
        channel_id="C0123456789",
        thread_ts="1717171717.123456",
        text="Echo: hello",
    )

    assert client.posts == [
        {
            "channel": "C0123456789",
            "thread_ts": "1717171717.123456",
            "text": "Echo: hello",
        }
    ]


def test_post_message_propagates_slack_errors_without_token_text() -> None:
    class FailingClient:
        def chat_postMessage(self, **kwargs: str) -> dict[str, object]:
            raise RuntimeError("channel_not_found")

    try:
        post_message(FailingClient(), channel_id="Cmissing", text="hello")
    except RuntimeError as exc:
        assert "xoxb-" not in str(exc)
        assert "channel_not_found" in str(exc)
    else:
        raise AssertionError("expected Slack client error to propagate")
