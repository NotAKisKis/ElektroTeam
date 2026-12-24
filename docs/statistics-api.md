# T12–T13: RabbitMQ + statistics

Local startup with Docker Desktop running. Run in PowerShell in the repository
root. Set the same local-only RabbitMQ password each session (do not commit it):

```powershell
$env:RABBITMQ_PASSWORD = Read-Host "Local RabbitMQ password"
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec backend python -m app.seed
docker compose exec backend python -m app.create_user admin --staff
```

The Docker database is separate from the local .sqlite3 file. The commands
above seed categories and create an admin in the container's named volume.
Skip admin creation if that username already exists. Do not delete volumes
to resolve ordinary startup problems. RabbitMQ keeps initial credentials in
its own volume; reuse the same password when restarting an existing volume.

- Frontend: http://127.0.0.1:5000 (existing Flask templates; integration pending).
- Backend/Swagger: http://127.0.0.1:8000/docs
- RabbitMQ management: http://127.0.0.1:15672 (user elektro by default).
- Statistics API: internal only, statistics-api:8001.

There are six containers: frontend, backend, publisher, RabbitMQ,
statistics-worker, statistics-api. The shop DB is shared only by backend and
publisher; statistics DB is shared only by worker and statistics-api.
RabbitMQ and the statistics API are not prerequisites for ordinary checkout.

## Event flow

Completing an order inserts an order_events row in the same SQLite transaction
as the status transition. A separate publisher polls pending events every two
seconds, sends persistent messages to durable queue elektro.order.completed,
waits for publisher confirmation, then marks the row published. If publish
fails, the row is retried. After an ambiguous delivery or crash before marking,
duplicates are possible. The consumer inserts completed_sales using unique
order_id, commits, then ACKs. Duplicate matching events do not increment
revenue. Invalid/conflicting payloads are rejected (not retained in a dead-letter
queue in this prototype). No customer contact data appears in the event.

```json
{"event":"order.completed","order_id":152,"completed_at":"2026-12-24T12:00:00Z","total_grosz":12999}
```

## Frontend API

GET /api/admin/statistics, staff session cookie, credentials: include.
Returns HTTP 200:

```json
{"completed_count": 1, "revenue_grosz": 12999}
```

Zero sales is a valid 200 with both values zero. HTTP 401 is missing/expired
session; 403 is nonstaff; 503 means statistics API unreachable or invalid
response. Display a loading state, a retry button and an error instead of
fabricating zero in case of 503. Because processing is asynchronous, numbers
can lag while the worker is stopped, even if the statistics API returns 200.
Refresh after completion and allow a manual refresh. Do not call internal
statistics-api directly from the browser.

## Real integration check

After startup, seeding and staff creation, run in the same PowerShell:

```powershell
& .\scripts\check-compose.ps1
```

It creates fictional test data in the Docker volume, stops the statistics
consumer, completes a demo order, prints the RabbitMQ queue, restarts the
consumer and checks that statistics increase by 1 sale / 12999 grosz.
Run only against an isolated demo without other in-flight orders. The test
keeps the demo records for subsequent inspection. It has not been run in the
author's environment (Docker not installed).

Troubleshooting:

```powershell
docker compose logs --tail 50 backend publisher statistics-worker statistics-api rabbitmq
docker compose exec -T rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged
docker compose down
```

down preserves named volumes. Do not use down -v unless intentionally deleting
demo data. For local Python-only testing install requirements and run pytest;
statistics endpoint returns 503 when the separate service is unavailable.

The prototype demonstrates at-least-once delivery with deduplication, not
unconditional exactly-once delivery or replicated high availability.
Only gross completed-order count/revenue are implemented, not date ranges,
top products or real accounting. No public deployment hardening is included.
