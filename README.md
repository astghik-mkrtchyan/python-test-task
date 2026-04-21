# Transaction event service

HTTP API for ingesting transaction events, converting amounts to USD, deduplicating by event id, and persisting to PostgreSQL. Work is queued on **Redis** and processed by **arq** workers.

**Layout:** `app/main.py` (app + static UI mount), `app/routers/` (HTTP routes), `app/deps.py` (DB session + Redis pool injection), `app/tasks.py` / `app/worker.py` (queue consumer), `app/processing.py` + `app/currency.py` (persist + FX).

## Run with Docker

You need [Docker](https://docs.docker.com/get-docker/) with Compose v2. From the project root:

```bash
docker compose up --build
```

That starts PostgreSQL, Redis, the API (`uvicorn`), and the worker (`arq`). Wait until the logs show the API listening; then use the URLs below.

| Service | URL |
|--------|-----|
| API | http://localhost:8000 |
| Test UI (browser) | http://localhost:8000/ui/ |
| Prometheus metrics (worker) | http://localhost:9090/metrics |

**Endpoints**

- `POST /events` — body: `id`, `user_id`, `amount`, `currency`, `timestamp` (ISO 8601). Returns `202` and enqueues work; the worker writes to the database.
- `GET /users/{user_id}/summary` — total USD and transaction count
- `GET /users/{user_id}/transactions` — query: `from`, `to`, `limit`, `offset`
- `GET /health`

## How to test

**1. Health check**

```bash
curl -s http://localhost:8000/health
```

You should see JSON with `"status":"ok"`.

**2. Browser UI**

Open http://localhost:8000/ui/ (or http://localhost:8000/ — it redirects to the UI). Use **Send event** to `POST /events`, then **User summary** / **User transactions** to read data back. After sending an event, wait a moment so the worker can persist the row before fetching summary or transactions.

**3. Same flow with curl**

```bash
curl -s -X POST http://localhost:8000/events \
  -H 'Content-Type: application/json' \
  -d '{"id":"evt-1","user_id":"u1","amount":"100.00","currency":"EUR","timestamp":"2026-06-01T12:00:00Z"}'

# Give the worker a short moment, then:

curl -s http://localhost:8000/users/u1/summary
curl -s 'http://localhost:8000/users/u1/transactions?limit=10'
```

Repeat the `POST` with the same `id` to confirm deduplication: totals should not double-count that event.

**4. Unit tests (no running stack required)**

Uses the same image as the API; tests are mocked and do not need Postgres or Redis:

```bash
docker compose run --no-deps --rm api pytest -q
```

## Design notes

**Queue.** Redis with arq provides a small, durable job queue and async workers suitable for the target throughput.

**Delivery.** Processing is **at-least-once**. Idempotency is enforced in the database: `ON CONFLICT DO NOTHING` on `event_id` prevents duplicate financial rows if a job is retried.

**Failures.** Transient DB or FX errors use exponential backoff inside the worker; if the handler still fails, the job remains in Redis and is retried up to `max_tries`.

**FX.** Live rates from the Frankfurter API; a limited static rate table is used only when the API is unavailable for supported currencies.

**Scaling.** Additional worker containers can share the same Redis queue. Higher load would warrant DB pooling tuning, optional read replicas for GET routes, and cached FX rates.
