from __future__ import annotations

from typing import Any, Mapping


def should_ignore_message(event: Mapping[str, Any], *, bot_user_id: str) -> bool:
    if event.get("bot_id"):
        return True
    if event.get("subtype"):
        return True
    if event.get("user") == bot_user_id:
        return True
    if not event.get("channel") or not event.get("ts"):
        return True
    return False


def resolve_thread_ts(event: Mapping[str, Any]) -> str:
    thread_ts = event.get("thread_ts") or event.get("ts")
    if not thread_ts:
        raise ValueError("message event is missing ts")
    return str(thread_ts)
