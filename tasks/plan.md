# Implementation Plan: Slack Socket Mode Service — V1

Source spec: [SPEC.md](../SPEC.md)

## Overview

Build a local/Docker Python service that connects to a personal Slack workspace over Socket Mode using Bolt for Python, reads every human message in joined public and private channels, ignores bot messages, posts a startup ping, and echoes human messages as thread replies. Packaging is Poetry. Tokens come from `.env`. V1 does not persist message IDs and does not show a thinking indicator.

## Architecture Decisions

- **Bolt for Python + Socket Mode.** Official Slack path for a local process with no public HTTP URL. Bolt owns reconnects and event acks.
- **Poetry 2.x.** `pyproject.toml` + `poetry.lock` are the dependency source of truth. Poetry manages the virtualenv. Runtime deps in the main group; `pytest` in `dev`.
- **Layout:** `src/` for application code, `tests/` for tests, `ops/` for shared Compose, `ops/slack/` for the Slack Dockerfile and dockerignore, `README.md` at the repo root. Poetry files stay at the root because Poetry expects `pyproject.toml` there.
- **Package split:** `src/slack_service/service/` owns Bolt, Socket Mode, listeners, and process start. `src/slack_service/utils/` owns filters and Slack write helpers. `config.py` stays a single module, not a config folder.
- **No empty `repository/` in V1.** Persistence is deferred; add `src/slack_service/repository/` when state is stored.
- **CLI entry** is `python -m slack_service` with subcommands `run` (default), `post`, and `reply`.
- **File size cap:** no source or test file exceeds 500 lines. Split by responsibility before that limit.
- **DRY:** logic used in more than one place lives in `utils/`. Startup ping, echo listener, and CLI `post`/`reply` all call `utils.messaging`. Thread routing and ignore rules live in `utils.filters`.
- **Write helpers take `(channel_id, thread_ts, text)`.** Immediate echo uses IDs from the live event. A later store can plug in without changing Slack call shape.
- **Thread routing.** If inbound `thread_ts` is present, reuse it; otherwise use inbound `ts`.
- **Ignore all bot traffic.** Drop events with `bot_id`, `subtype=bot_message`, this bot’s user id, or any non-user subtype (`message_changed`, `channel_join`, and similar).
- **Listen everywhere the bot is a member.** Public (`message.channels`) and private (`message.groups`). Startup ping goes only to `SLACK_DEFAULT_CHANNEL_ID`.
- **`.env` via `python-dotenv` locally.** Docker uses `--env-file .env`, which injects the same variables. Tokens are never logged.
- **Cache bot user id at startup** with `auth.test`, then reuse it in the ignore filter.
- **Unit tests mock Slack.** Live Socket Mode checks are manual against the operator’s workspace.
- **Quality checks happen twice.** Planning assigns shared helpers and folder boundaries so tasks do not invent duplicate Slack calls. Implementation enforces the 500-line cap and extracts a helper as soon as a second call site appears.

## Dependency Graph

```
Poetry project skeleton
    │
    ├── config (.env validation)
    │       │
    │       ├── messaging helpers (post / reply)
    │       │       │
    │       │       ├── startup ping
    │       │       └── CLI post / reply
    │       │
    │       └── Bolt Socket Mode process
    │               │
    │               └── filters + echo listener
    │
    └── ops/ Docker Compose + README
```

Foundations first: Poetry, `src`/`tests`/`ops` layout, config, write helpers, filters. Then the long-running Socket Mode process, echo path, CLI, container, docs.

## Implementation Order

1. Scaffold Poetry project and empty package so `poetry run pytest` works.
2. Load and validate config from environment / `.env`.
3. Implement `post_message` and `reply_in_thread` against a fake Slack client.
4. Implement ignore rules and thread_ts selection.
5. Start Bolt Socket Mode, cache bot user id, post startup ping.
6. Echo human messages in-thread and ignore bot messages.
7. Add CLI `post` and `reply`.
8. Add `ops/slack/Dockerfile`, `ops/docker-compose.yml`, and `ops/slack/Dockerfile.dockerignore`; install from Poetry lock.
9. Write root README and run the live checklist.

Tasks 3 and 4 can proceed in parallel after Task 2. Tasks 8 and 9 can proceed after Task 7. Live Slack verification needs the operator’s tokens and cannot be fully automated here.

## Task List

See [tasks/todo.md](todo.md).

### Phase 1: Foundation
- [x] Task 1: Scaffold Poetry project and `src` / `tests` / `ops` layout
- [x] Task 2: Load and validate Slack config
- [x] Task 3: Implement channel post and thread reply helpers
- [x] Task 4: Implement message ignore rules and thread routing

### Checkpoint: Foundation
- [x] `poetry run pytest` passes
- [x] Config, messaging, and filters are unit-tested with Slack mocked
- [x] Shared write/filter helpers live in `utils/`; no file exceeds 500 lines
- [x] Review with human before Socket Mode work

### Phase 2: Core Slack path
- [x] Task 5: Connect Socket Mode and post startup ping
- [x] Task 6: Echo human messages in thread
- [x] Task 7: Add CLI post and reply commands

### Checkpoint: Core Slack path
- [x] Local process connects with `.env` tokens
- [x] Startup ping, public echo, and self-ignore work live
- [x] CLI post works live
- [x] Review with human before packaging

### Phase 3: Run anywhere locally
- [x] Task 8: Docker Compose under `ops/`
- [x] Task 9: Root README and V1 live checklist

### Checkpoint: Complete
- [x] V1 signed off as good enough
- [x] Ready for review

## Sign-off

- Spec approved
- Plan approved
- Implementation signed off on 2026-12-22
- Deferred live checks: private-channel echo, thread-reply echo, CLI `reply`, Compose live ping/echo

## Parallelization Opportunities

- After Task 2: Task 3 (messaging) and Task 4 (filters) are independent.
- After Task 7: Task 8 (Docker) and Task 9 (README) can overlap, but README should mention the final Docker commands.
- Live Slack checks stay sequential and operator-driven.

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Slack app missing Socket Mode, scopes, or event subscriptions | High | README lists exact app settings; Task 5 fails fast on `auth.test` / connect errors |
| Bot not invited to the test channel | High | Live checklist requires `/invite`; post errors surface `not_in_channel` |
| Echo loop if bot messages are processed | High | Task 4 filters all `bot_id` / `bot_message`; Task 6 live check confirms no second echo |
| Python 3.15 compatibility with slack-bolt | Medium | Packages list 3.15; if install fails, pin Poetry env to 3.13 |
| `.env` loaded locally but missing in Docker | Medium | Docker run uses `--env-file .env`; process reads `os.environ` either way |
| Poetry-in-Docker install complexity | Medium | Build context is repo root; Compose file lives in `ops/`; lock file committed |
| Tokens leak into logs or git | High | `.gitignore` includes `.env`; log messages never include token values |
| Listener, CLI, and startup ping duplicate Slack writes | Medium | All writes go through `utils.messaging`; planning already assigns that helper |
| A module grows past 500 lines | Low | Split `service/` vs `utils/` now; check line counts at each checkpoint |

## Open Questions

None. Spec defaults were accepted with approval:

1. Echo text is `Echo: <original message>`.
2. Listen in every joined public/private channel.
3. Ignore every bot message.
