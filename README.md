# URL Shortener + Analytics

A link-shortening service with asynchronous click analytics.
Stack: **FastAPI · PostgreSQL · SQLAlchemy 2.0 (async) · Alembic · Celery + Beat · Redis · Docker**.

## Features

- Create short links (auto-generated code or custom alias), expiration, deactivation.
- `GET /{code}` redirect with hot-link caching in Redis (cache-aside).
- Non-blocking click tracking via Celery; periodic roll-up into daily stats (Beat).
- Per-link statistics: totals, by day, top referrers, devices/browsers, countries.
- Rate limiting on management endpoints, `/health`, Prometheus metrics at `/metrics`.

## Run

```bash
cp .env.example .env
docker compose up --build
```

Starts `api` (migrations + server), `worker`, `beat`, `postgres`, `redis`.
API: http://localhost:8000 · Swagger: http://localhost:8000/docs

## Usage

```bash
# create a link
curl -X POST http://localhost:8000/links \
  -H "X-API-Key: dev-api-key" -H "Content-Type: application/json" \
  -d '{"original_url": "https://example.com/very/long/path"}'

# follow the short link (returns 307)
curl -i http://localhost:8000/<code>

# statistics
curl http://localhost:8000/links/1/stats -H "X-API-Key: dev-api-key"
```

## Development

```bash
pip install ".[dev]"
ruff check . && ruff format --check . && mypy app
pytest -q            # requires a running PostgreSQL and Redis (see .env)
```

## Architecture

```
client → FastAPI ──cache-aside──> Redis
            │  └─enqueue click──> Celery (worker) ──> PostgreSQL (click_events)
            │                      Celery Beat ─────> daily_stats (roll-ups)
            └─ management / stats ──────────────────> PostgreSQL (links, daily_stats)
```

## Layout

- `app/api` — routers (links, redirect, health)
- `app/services` — business logic (codes, cache-aside, statistics)
- `app/tasks` — Celery app and tasks (click recording, aggregation, cleanup)
- `app/models` — SQLAlchemy models; `alembic/` — migrations
- `tests/` — unit and integration tests
