from __future__ import annotations

from typing import Any, Protocol


class SlackChatClient(Protocol):
    def chat_postMessage(self, **kwargs: Any) -> Any: ...


def post_message(client: SlackChatClient, channel_id: str, text: str) -> Any:
    return client.chat_postMessage(channel=channel_id, text=text)


def reply_in_thread(
    client: SlackChatClient,
    channel_id: str,
    thread_ts: str,
    text: str,
) -> Any:
    return client.chat_postMessage(
        channel=channel_id,
        thread_ts=thread_ts,
        text=text,
    )
