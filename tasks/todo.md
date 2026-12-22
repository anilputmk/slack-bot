# Task List: Slack Socket Mode Service — V1

Source spec: [SPEC.md](../SPEC.md)  
Plan: [tasks/plan.md](plan.md)

## Task 1: Scaffold Poetry project and `src` / `tests` / `ops` layout

**Description:** Create the Poetry project and the V1 folder layout: `src/slack_service` with `service/` and `utils/`, `tests/`, empty `ops/` placeholder if needed, `.gitignore`, and `.env.example`. README stays at the root when Task 9 lands.

**Acceptance criteria:**
- [x] `poetry install` succeeds from a clean checkout using committed `pyproject.toml` and `poetry.lock`
- [x] Package imports as `slack_service`; `service` and `utils` packages exist
- [x] `.env` is gitignored; `.env.example` lists the three required variables
- [x] No `repository/` package is created in V1

**Verification:**
- [x] Tests pass: `poetry run pytest` (empty/placeholder suite is fine)
- [x] Build succeeds: `poetry run python -c "import slack_service"`
- [x] Manual check: layout matches SPEC.md (`src/`, `tests/`, `ops/`); `.gitignore` contains `.env` and `.venv`

**Dependencies:** None

**Files likely touched:**
- `pyproject.toml`
- `poetry.lock`
- `src/slack_service/__init__.py`
- `src/slack_service/service/__init__.py`
- `src/slack_service/utils/__init__.py`
- `.gitignore`
- `.env.example`

**Estimated scope:** Medium: 3-5 files

## Task 2: Load and validate Slack config

**Description:** Read `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`, and `SLACK_DEFAULT_CHANNEL_ID` from the environment, loading `.env` locally. Fail fast with a clear error if a required value is missing. Never log token values.

**Acceptance criteria:**
- [x] Valid env produces a config object with the three fields
- [x] Missing any required variable raises a clear error
- [x] Token values are not included in error or log output

**Verification:**
- [x] Tests pass: `poetry run pytest tests/test_config.py`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: unset a variable and confirm startup fails before connecting

**Dependencies:** Task 1

**Files likely touched:**
- `src/slack_service/config.py`
- `tests/test_config.py`
- `pyproject.toml`

**Estimated scope:** Small: 1-2 files

## Task 3: Implement channel post and thread reply helpers

**Description:** Add `post_message` and `reply_in_thread` that call Slack `chat.postMessage`. Thread replies pass `thread_ts`. Helpers accept a Slack client so unit tests can use a fake.

**Acceptance criteria:**
- [x] `post_message` sends `channel` + `text` with no `thread_ts`
- [x] `reply_in_thread` sends `channel` + `thread_ts` + `text`
- [x] Slack API failures are raised or logged without leaking tokens

**Verification:**
- [x] Tests pass: `poetry run pytest tests/test_messaging.py`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: helper signatures match `(client, channel_id, text)` and `(client, channel_id, thread_ts, text)`

**Dependencies:** Task 1

**Files likely touched:**
- `src/slack_service/utils/messaging.py`
- `tests/test_messaging.py`

**Estimated scope:** Small: 1-2 files

## Task 4: Implement message ignore rules and thread routing

**Description:** Decide whether an inbound `message` event should be processed, and which `thread_ts` to use for the echo. These helpers live in `utils/` because the listener is the V1 caller and later features will reuse them.

**Acceptance criteria:**
- [x] Human top-level messages are processed; reply `thread_ts` equals inbound `ts`
- [x] Human thread replies are processed; reply `thread_ts` equals inbound `thread_ts`
- [x] Events with `bot_id`, `subtype=bot_message`, this bot’s user id, or system subtypes are ignored

**Verification:**
- [x] Tests pass: `poetry run pytest tests/test_filters.py`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: fixture events cover public, private, thread reply, bot echo, and `message_changed`

**Dependencies:** Task 1

**Files likely touched:**
- `src/slack_service/utils/filters.py`
- `tests/test_filters.py`

**Estimated scope:** Small: 1-2 files

## Checkpoint: After Tasks 1-4
- [x] `poetry run pytest` passes
- [x] Config, messaging, and filters work without a live Slack connection
- [x] Write and filter helpers live in `src/slack_service/utils/`
- [x] No source or test file exceeds 500 lines
- [x] Review with human before proceeding

## Task 5: Connect Socket Mode and post startup ping

**Description:** Build the Bolt app, start `SocketModeHandler`, cache the bot user id from `auth.test`, and post one top-level ping to `SLACK_DEFAULT_CHANNEL_ID` through `utils.messaging.post_message`.

**Acceptance criteria:**
- [x] `poetry run python -m slack_service` connects with Socket Mode and stays running
- [x] Startup ping appears as a new top-level message in `SLACK_DEFAULT_CHANNEL_ID`
- [x] Missing/invalid tokens fail with a clear error and no token values in logs

**Verification:**
- [x] Tests pass: `poetry run pytest`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: start the service with real `.env` tokens and confirm the ping in Slack

**Dependencies:** Task 2, Task 3

**Files likely touched:**
- `src/slack_service/service/app.py`
- `src/slack_service/service/runner.py`
- `src/slack_service/__main__.py`
- `src/slack_service/utils/messaging.py`

**Estimated scope:** Medium: 3-5 files

## Task 6: Echo human messages in thread

**Description:** Listen for `message` events, ignore bot/system messages via `utils.filters`, and reply in thread with `Echo: <original message>` via `utils.messaging`. Do not copy Slack write or ignore logic into the listener.

**Acceptance criteria:**
- [x] Human message in a joined public channel gets exactly one threaded echo
- [ ] Human message in a joined private channel gets exactly one threaded echo
- [ ] Human reply inside a thread is echoed into that same thread
- [x] Bot messages, including the echo and startup ping, produce no further reply

**Verification:**
- [x] Tests pass: `poetry run pytest`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: live public channel echo and self-ignore confirmed; private channel and thread-reply echo left for later

**Dependencies:** Task 4, Task 5

**Files likely touched:**
- `src/slack_service/service/app.py`
- `src/slack_service/utils/filters.py`
- `src/slack_service/utils/messaging.py`

**Estimated scope:** Medium: 3-5 files

## Task 7: Add CLI post and reply commands

**Description:** Extend `python -m slack_service` with `post` and `reply` so the operator can write a top-level message or a threaded reply without waiting for an inbound event. CLI commands call the same `utils.messaging` helpers as the listener and startup ping.

**Acceptance criteria:**
- [x] `post --channel ... --text ...` creates a top-level channel message
- [ ] `reply --channel ... --thread-ts ... --text ...` lands in the given thread
- [x] Default `run` (or no subcommand) still starts the Socket Mode service

**Verification:**
- [x] Tests pass: `poetry run pytest`
- [x] Build succeeds: `poetry run python -m slack_service --help`
- [x] Manual check: CLI `post` confirmed live; CLI `reply` left for later

**Dependencies:** Task 3, Task 5

**Files likely touched:**
- `src/slack_service/__main__.py`
- `src/slack_service/utils/messaging.py`
- `src/slack_service/config.py`

**Estimated scope:** Small: 1-2 files

## Checkpoint: After Tasks 5-7
- [x] Local Socket Mode process connects and stays up
- [x] Startup ping, public echo, self-ignore, and CLI post work live
- [x] `poetry run pytest` still passes
- [x] CLI, ping, and echo share `utils.messaging`; no file exceeds 500 lines
- [x] Review with human before proceeding

## Task 8: Docker Compose under `ops/`

**Description:** Add `ops/slack/Dockerfile`, `ops/docker-compose.yml`, and `ops/slack/Dockerfile.dockerignore`. The image installs from `poetry.lock` and runs the Socket Mode service in `/slack`. Compose uses the repo root as build context and loads `.env` at runtime.

**Acceptance criteria:**
- [x] `docker compose -f ops/docker-compose.yml build` succeeds
- [ ] The container connects and posts the startup ping
- [x] Image does not copy `.env` or bake tokens into layers
- [x] Dockerfile, Compose file, and dockerignore live under `ops/`, not the repo root

**Verification:**
- [x] Tests pass: `poetry run pytest`
- [x] Build succeeds: `docker compose -f ops/docker-compose.yml build`
- [ ] Manual check: container stays connected and echoes a human channel message

**Dependencies:** Task 6, Task 7

**Files likely touched:**
- `ops/slack/Dockerfile`
- `ops/docker-compose.yml`
- `ops/slack/Dockerfile.dockerignore`
- `pyproject.toml`

**Estimated scope:** Small: 1-2 files

## Task 9: Root README and V1 live checklist

**Description:** Put `README.md` at the repo root. Document Slack app setup, Poetry install, `.env`, local run, Compose from `ops/`, CLI usage, and the live verification checklist.

**Acceptance criteria:**
- [x] README lists required Slack scopes, events, Socket Mode, and bot invite steps
- [x] README includes Poetry, local, `docker compose -f ops/docker-compose.yml`, and CLI commands from SPEC.md
- [x] README includes the seven-item live checklist
- [x] README lives at the repo root

**Verification:**
- [x] Tests pass: `poetry run pytest`
- [x] Build succeeds: `poetry run python -m compileall src`
- [x] Manual check: a fresh reader can follow README from install to live echo

**Dependencies:** Task 8

**Files likely touched:**
- `README.md`

**Estimated scope:** XS: 1 file

## Checkpoint: Complete
- [x] V1 implementation signed off by the operator
- [x] `poetry run pytest` passes
- [x] Local Socket Mode, startup ping, public echo, and CLI post verified live
- [x] Layout is `src/`, `tests/`, `ops/`, README at root
- [x] No source or test file exceeds 500 lines
- [x] Ready for review

## Sign-off

- Spec approved
- Plan approved
- Implementation signed off on 2026-12-22 as V1 good enough
- Deferred live checks: private-channel echo, thread-reply echo, CLI `reply`, Compose live ping/echo
