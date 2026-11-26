# PulseWatch API

Uptime and latency monitoring API built with **FastAPI**, **SQLAlchemy 2.0** and **Prometheus**.

Register HTTP targets, run checks on demand or from the background worker, and read uptime
percentage and latency history per target.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-11%20passing-brightgreen)
![License](https://img.shields.io/badge/license-MIT-blue)

![Swagger UI](docs/swagger.png)

Real responses from a local run:

![API responses](docs/demo.png)

## Why this exists

Most "uptime" tools are black boxes: you pay, you point them at a URL, you get a green dot.
PulseWatch is the small version of that problem solved end to end - a real HTTP client with
timeouts, a database of every check, an uptime calculation, and metrics a Prometheus server
can scrape. It is also an example of the kind of code I run in production: explicit
configuration, no hidden state, and tests that cover the failure paths.

## Stack

| Layer | Choice |
|---|---|
| API | FastAPI + Pydantic v2 |
| Persistence | SQLAlchemy 2.0 (SQLite by default, PostgreSQL via `PULSEWATCH_DATABASE_URL`) |
| HTTP checks | httpx (async, with per-target timeout) |
| Auth | `X-API-Key` header |
| Observability | `/metrics` in Prometheus text format |
| Tests | pytest + respx (mocked outbound HTTP) |

## Architecture

```
              ┌──────────────┐        ┌──────────────────┐
   client ───▶│  FastAPI app │───────▶│  SQLite/Postgres │
              │  /targets    │        │  targets, checks │
              └──────┬───────┘        └──────────────────┘
                     │ execute_check()
                     ▼
              ┌──────────────┐        ┌──────────────────┐
              │  httpx client│───────▶│  monitored URL    │
              └──────────────┘        └──────────────────┘
                     ▲
              ┌──────┴───────┐
              │ worker loop  │  (python -m app.worker)
              └──────────────┘
```

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt

set PULSEWATCH_API_KEY=dev-key  # Windows
export PULSEWATCH_API_KEY=dev-key  # Linux/macOS

uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive OpenAPI documentation.

Optional worker (checks every target on its own interval):

```bash
python -m app.worker
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness + number of targets (public) |
| GET | `/targets` | List targets |
| POST | `/targets` | Create a target |
| GET | `/targets/{id}` | Read one target |
| PATCH | `/targets/{id}` | Update fields |
| DELETE | `/targets/{id}` | Delete target and its history |
| POST | `/targets/{id}/check` | Run a check now |
| GET | `/targets/{id}/checks?limit=20` | Check history |
| GET | `/targets/{id}/uptime` | Uptime %, average latency |
| GET | `/metrics` | Prometheus exposition |

### Example

```bash
curl -X POST http://127.0.0.1:8000/targets \
  -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"name":"my-api","url":"https://example.com/health","interval_seconds":30}'

curl -X POST http://127.0.0.1:8000/targets/1/check -H "X-API-Key: dev-key"

curl http://127.0.0.1:8000/targets/1/uptime -H "X-API-Key: dev-key"
# {"target_id":1,"checks":1,"ok_count":1,"uptime_percentage":100.0,"avg_latency_ms":42.7}
```

## Tests

```bash
pytest -q
```

```
11 passed in 1.73s
```

![Tests](docs/tests.png)

The suite covers authentication, duplicate names, validation, the happy path, an HTTP 500,
and a connection error (using `respx` to mock the outbound request, so no network is needed).

## Operational notes

- One process, one loop, no broker: the worker is intentionally small. It survives a failed
  cycle and keeps going.
- The database schema is created on startup; for real deployments run a migration tool.
- Every check is stored, so retention is a policy decision: prune `checks` older than X days
  with a cron job (or a `DELETE ... WHERE checked_at < now() - interval '30 days'`).

## License

MIT

