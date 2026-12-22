# Slack Socket Mode Service

Local Python service that connects to Slack over Socket Mode, reads human messages in joined public and private channels, and writes messages back. Bot messages are ignored so echoes cannot loop.

V1 runs on a laptop or in Docker. It does not persist message IDs and does not show a thinking indicator.

## Slack app setup

[https://app.slack.com/app-settings/T0ATNA0JPS8/A0ATJNJ3CSW/general](https://app.slack.com/app-settings/T0ATNA0JPS8/A0ATJNJ3CSW/general)

Use the Slack app you already have.

1. Enable **Socket Mode**.
2. Create an app-level token with `connections:write`. This is `SLACK_APP_TOKEN` (`xapp-...`).
3. Add bot scopes:
   - `chat:write`
   - `channels:history`
   - `groups:history`
4. Subscribe to bot events `message.channels` and `message.groups`.
5. Reinstall the app if scopes changed.
6. Invite the bot to every public and private channel you want to test.

## Local setup

```bash
poetry env use python3
poetry install
cp .env.example .env
```

Fill `.env` with your tokens and default channel ID:

```
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
SLACK_DEFAULT_CHANNEL_ID=C0123456789
```

Do not commit `.env`.

## Run locally

```bash
poetry run python -m slack_service
```

On startup the service posts `Slack socket service is online.` to `SLACK_DEFAULT_CHANNEL_ID`. Human messages in joined channels get a threaded reply: `Echo: <original message>`.

Manual writes:

```bash
poetry run python -m slack_service post --channel "$SLACK_DEFAULT_CHANNEL_ID" --text "hello from cli"
poetry run python -m slack_service reply --channel "$SLACK_DEFAULT_CHANNEL_ID" --thread-ts "1717171717.123456" --text "threaded reply"
```

## Tests

```bash
poetry run pytest
```

Unit tests mock Slack. They do not call the live API.

## Docker

Shared Compose lives in `ops/docker-compose.yml`. Slack image files live in `ops/slack/`, and the container runs in `/slack`. Later services such as Postgres or DynamoDB can be added under `ops/` without mixing into this service.

From the repo root:

```bash
docker compose -f ops/docker-compose.yml up --build
```

Compose reads `.env` at runtime. Tokens are not copied into the image.

## Live checklist

1. Service starts and logs a successful Socket Mode connection.
2. Startup ping appears as a new top-level message in `SLACK_DEFAULT_CHANNEL_ID`.
3. Human message in a joined public channel gets a threaded `Echo: ...` reply.
4. Human message in a joined private channel gets the same threaded echo.
5. Human reply inside an existing thread gets an echo in that same thread.
6. Bot echo does not produce a second echo.
7. CLI `post` creates a top-level message; CLI `reply` lands in the given thread.
