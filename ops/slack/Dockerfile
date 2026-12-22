FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

WORKDIR /slack

RUN pip install --no-cache-dir poetry==2.5.1

COPY pyproject.toml poetry.lock ./
COPY src ./src

RUN poetry install --only main --no-interaction || (sleep 5 && poetry install --only main --no-interaction)

CMD ["python", "-m", "slack_service"]
