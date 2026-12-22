# Spec: Slack Socket Mode Service — V1

## Objective

Rebuild a local Slack Socket Mode service in this folder. The original org repo is unavailable. V1 is a long-running Python process that connects to a personal Slack workspace over Socket Mode, reads every human message in public and private channels the bot has joined, and writes messages back.

**User:** the developer running this on a laptop or in Docker, testing against a personal Slack workspace.

**Success looks like:** start the process with tokens in `.env`, see a startup ping in the configured channel, post a human message in a joined public or private channel, and receive a threaded echo from the bot. The bot’s own messages never trigger another reply.

### User stories

1. As the operator, I start the service locally or in Docker and it stays connected to Slack over Socket Mode.
2. As the operator, I receive a startup ping in `SLACK_DEFAULT_CHANNEL_ID` so I know the bot can write.
3. As a channel member, I post a message in a public or private channel the bot has joined, and the bot replies in that message’s thread.
4. As the operator, I can post a new top-level channel message and a threaded reply through the service’s write helpers (used by startup ping, echo, and a small CLI).
5. As a channel member, I never see the bot echo its own messages.

### Message identity and persistence

Slack identifies a message by `channel` + `ts`. `ts` is the message ID, unique within that channel. Source: [Retrieving messages](https://docs.slack.dev/messaging/retrieving-messages).

To reply in a thread, `chat.postMessage` takes `thread_ts` set to the **parent** message `ts`. Source: [Sending and scheduling messages](https://docs.slack.dev/messaging/sending-and-scheduling-messages).

Thread routing rule for V1:

- If the inbound event has `thread_ts`, reply with that `thread_ts` (stay in the existing thread).
- Otherwise reply with `thread_ts` = inbound `ts` (start a thread on that top-level message).

**V1 does not persist message IDs.** Immediate echo already has `channel`, `ts`, and optional `thread_ts` on the event. Persistence becomes necessary in a later version when work is delayed, the process restarts mid-conversation, or a future task must reply to a thread without the original event in memory. V1 write helpers accept `(channel_id, thread_ts, text)` so a later store can plug in without changing Slack call shape.

### Thinking / waiting indicator

The native Slack “thinking / working” UX is an Agents feature:

- Declare the app as an agent.
- Call `agents.sessions.setStatus` with `status: "processing"` plus `channel_id` and `thread_ts`. Slack shows a loading indicator in that thread.
- After the reply, set `status: "active"`.

Sources: [Agent sessions](https://docs.slack.dev/ai/agent-sessions), [agents.sessions.setStatus](https://docs.slack.dev/reference/methods/agents.sessions.setStatus). The older `assistant.threads.setStatus` still exists through a compatibility bridge and is being replaced.

A simpler non-agent pattern is: post a placeholder such as “Thinking…” in the thread, then `chat.update` that message with the real reply. Source: [chat.update](https://docs.slack.dev/reference/methods/chat.update).

V1 echo is immediate, so neither pattern is required. Both are deferred to V2.

## Tech Stack

| Piece | Choice | Why |
|---|---|---|
| Language | Python 3.12+ (local 3.15 is fine) | Matches the original service; `slack-bolt` 1.31.2 and `slack-sdk` 3.53.0 require `>=3.7` and list 3.15 |
| Framework | Bolt for Python (`slack-bolt`) | Official Socket Mode app framework; built on the Python Slack SDK |
| SDK | `slack-sdk` (via Bolt) | Web API + Socket Mode client |
| Transport | Socket Mode WebSocket | Local/Docker with no public HTTP URL. Source: [Using Socket Mode](https://docs.slack.dev/apis/events-api/using-socket-mode) |
| Config | `.env` + environment variables | Operator already has app tokens |
| Packaging | Poetry 2.x (`pyproject.toml` + `poetry.lock`); Poetry-managed virtualenv locally; Docker image for the same process | Lock file and dependency groups for later persistence, agent, and thinking work |
| Tests | `pytest` | Unit tests with Slack mocked |

Bolt Socket Mode startup, from Slack docs:

```python
import os
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

app = App(token=os.environ["SLACK_BOT_TOKEN"])

if __name__ == "__main__":
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()
```

Source: [Bolt for Python Socket Mode](https://docs.slack.dev/tools/bolt-python/concepts/socket-mode)

## Commands

```bash
# Setup (Poetry creates and manages the virtualenv)
poetry env use python3
poetry install
cp .env.example .env   # then fill tokens and channel id

# Run locally
poetry run python -m slack_service

# Manual write checks
poetry run python -m slack_service post --channel "$SLACK_DEFAULT_CHANNEL_ID" --text "hello from cli"
poetry run python -m slack_service reply --channel "$SLACK_DEFAULT_CHANNEL_ID" --thread-ts "1717171717.123456" --text "threaded reply"

# Test / lint
poetry run pytest
poetry run python -m compileall src

# Docker
docker compose -f ops/docker-compose.yml up --build
```

Poetry still uses an isolated virtualenv; it creates and owns that env. Do not also run `python3 -m venv` for this project. Commit `pyproject.toml` and `poetry.lock`. Add runtime deps with `poetry add <pkg>` and test deps with `poetry add --group dev <pkg>`.

## Project Structure

Root holds project metadata and docs. Application code lives under `src/`. Tests live under `tests/`. Shared Compose lives in `ops/`. Slack container files live under `ops/slack/` so later databases and other components can be added beside this service.

```
.
├── README.md
├── SPEC.md
├── pyproject.toml
├── poetry.lock
├── .env.example
├── .gitignore
├── src/slack_service/
│   ├── __init__.py
│   ├── __main__.py              # CLI: run | post | reply
│   ├── config.py                # env loading and validation
│   ├── service/
│   │   ├── __init__.py
│   │   ├── app.py               # Bolt app, Socket Mode handler, listeners
│   │   └── runner.py            # process start, startup ping
│   └── utils/
│       ├── __init__.py
│       ├── filters.py           # ignore bot/self/subtype messages
│       └── messaging.py         # post_message, reply_in_thread
├── tests/
│   ├── test_config.py
│   ├── test_filters.py
│   └── test_messaging.py
├── ops/
│   ├── docker-compose.yml
│   └── slack/
│       ├── Dockerfile
│       └── Dockerfile.dockerignore
└── tasks/
    ├── plan.md
    └── todo.md
```

V1 has no `repository/` package. Persistence is deferred; add `src/slack_service/repository/` when message IDs or other state are stored. Do not create an empty repository layer in V1.

## Code Style

- Package under `src/slack_service`, split into `service/` and `utils/`.
- Explicit names: `post_message`, `reply_in_thread`, `should_ignore_message`.
- Secrets only from the environment.
- Type hints on public functions.
- Log connection, ignored events, inbound human messages, and Slack API errors. Never log token values.
- No source or test file exceeds 500 lines. Split by responsibility before that limit.
- If the same logic is needed in more than one place, put it in `utils/` (or another shared module) and call it. CLI `post`/`reply`, startup ping, and the echo listener all use `utils.messaging`.

Example listener shape:

```python
@app.event("message")
def on_message(event, client, logger):
    if should_ignore_message(event, bot_user_id=bot_user_id):
        return
    thread_ts = resolve_thread_ts(event)
    reply_in_thread(
        client,
        channel_id=event["channel"],
        thread_ts=thread_ts,
        text=f"Echo: {event.get('text', '')}",
    )
```

Ignore rules for V1:

- Message has `bot_id`, or `subtype` is `bot_message`
- `user` equals this app’s bot user id
- Any `subtype` other than a normal user message (`message_changed`, `message_deleted`, `channel_join`, `channel_leave`, and the rest of the hidden/system subtypes)

Human thread replies are in scope: they are normal `message` events with `thread_ts` set.

## Testing Strategy

| Level | What | How |
|---|---|---|
| Unit | Ignore filters, thread_ts selection, config validation, write helper argument mapping | `pytest` with a fake Slack client |
| Manual live | Socket Mode connect, startup ping, public channel echo, private channel echo, bot does not echo itself, CLI post and reply | Personal workspace, tokens in `.env` |

Coverage expectation: filters, config, and messaging helpers covered by unit tests. Live Slack I/O is verified manually; unit tests do not call Slack.

Live checklist:

1. Service starts and logs a successful Socket Mode connection.
2. Startup ping appears as a new top-level message in `SLACK_DEFAULT_CHANNEL_ID`.
3. Human message in a joined **public** channel gets a threaded `Echo: …` reply.
4. Human message in a joined **private** channel gets the same threaded echo.
5. Human reply inside an existing thread gets an echo in that same thread.
6. Bot echo does not produce a second echo.
7. CLI `post` creates a top-level message; CLI `reply` lands in the given thread.

## Slack App Configuration

The operator already has an app. Before the first live run, the app needs:

**Socket Mode:** enabled.

**App-level token:** `connections:write` → `SLACK_APP_TOKEN` (`xapp-…`).

**Bot token scopes:**

- `chat:write` — post and reply
- `channels:history` — read public channel messages (`message.channels`)
- `groups:history` — read private channel messages (`message.groups`)

**Event subscriptions (bot events):** `message.channels`, `message.groups`.

**Membership:** invite the bot to every public and private channel under test.

`channels:read` / `groups:read` are unnecessary in V1 because channel IDs come from events, `.env`, or CLI flags. `chat:write.public` is unnecessary because the bot is invited to the channel before posting.

Sources: [message.channels](https://docs.slack.dev/reference/events/message.channels), [message.groups](https://docs.slack.dev/reference/events/message.groups), [channels:history](https://docs.slack.dev/reference/scopes/channels.history), [groups:history](https://docs.slack.dev/reference/scopes/groups.history), [chat:write](https://docs.slack.dev/reference/scopes/chat.write).

## Environment

`.env.example`:

```
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
SLACK_DEFAULT_CHANNEL_ID=C0123456789
```

- `SLACK_BOT_TOKEN` and `SLACK_APP_TOKEN` are required.
- `SLACK_DEFAULT_CHANNEL_ID` is required for the startup ping. Public IDs start with `C`; private IDs often start with `G` or `C` depending on workspace age. The service treats the value as an opaque conversation ID.
- `.env` is gitignored.

## Boundaries

- **Always:** keep tokens out of git and logs; ignore this bot’s messages; ack/handle events through Bolt; run unit tests before claiming V1 done; invite the bot to the test channel; install and run through Poetry; commit `poetry.lock`; keep every source/test file at or under 500 lines; extract a helper when the same logic is used in more than one place.
- **Ask first:** adding a database, enabling Agents / thinking UX, listening to DMs, adding slash commands, changing Slack app scopes beyond the V1 list, adding dependencies beyond Bolt, pytest, and a `.env` loader.
- **Never:** commit `.env` or tokens; implement raw Socket Mode protocol by hand; use legacy RTM; deploy to cloud; echo bot messages; persist message IDs in V1; mix pip/`requirements.txt` installs with Poetry for this repo.

## Success Criteria

V1 is done when all of the following are true:

1. `poetry run python -m slack_service` connects with Socket Mode using `.env` tokens and stays running.
2. The same process runs with `docker compose -f ops/docker-compose.yml up --build`.
3. Startup posts one top-level ping to `SLACK_DEFAULT_CHANNEL_ID`.
4. Every human message in a joined public channel produces exactly one threaded echo.
5. Every human message in a joined private channel produces exactly one threaded echo.
6. A human reply inside a thread is echoed into that same thread.
7. Bot messages, including the echo and the startup ping, produce no further reply.
8. CLI `post` writes a new top-level message; CLI `reply` writes a threaded reply using `channel` + `thread_ts`.
9. `poetry run pytest` for filters, config, and messaging helpers passes.
10. README at the repo root documents Slack app setup, Poetry install, `.env`, local run, Docker Compose from `ops/`, and the live checklist.
11. `pyproject.toml` and `poetry.lock` are the dependency source of truth.
12. Layout matches this spec: `src/`, `tests/`, `ops/`, README at root. No source or test file exceeds 500 lines.

## Out of Scope (Deferred)

- Persist `channel` + `ts` / `thread_ts` for later replies after restart or delayed work — V1 replies from the live event.
- Native thinking/working indicator via Agents (`agents.sessions.setStatus`) — needs agent app declaration and extra session lifecycle.
- Placeholder “Thinking…” + `chat.update` — useful once replies are slow; V1 echo is immediate.
- Direct messages and group DMs (`message.im`, `message.mpim`).
- Slash commands, Block Kit, modals, reactions.
- LLM / question answering.
- Multi-workspace OAuth install flow.
- Cloud deploy, public HTTP Events API, Marketplace listing.
- Database, queue, or web UI.

## Resolved Decisions

Approved with the spec:

1. Echo text is `Echo: <original message>`.
2. The service processes every human message in every public and private channel the bot has joined. `SLACK_DEFAULT_CHANNEL_ID` is used for the startup ping and as the default CLI target.
3. Ignore every message with `bot_id` or `subtype=bot_message`, including this service’s own messages and other bots.
4. Source and test files stay at or under 500 lines. Shared logic lives in helpers/utils.
5. Repo layout is `src/`, `tests/`, `ops/`; README stays at the root. `repository/` waits for persistence.
