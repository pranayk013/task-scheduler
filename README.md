# Task Scheduler — Background Job Queue & Processor

A production-style background task scheduler and job processor built with **Python**, **FastAPI**, **Redis**, and **PostgreSQL**. Features include priority queues, retry with exponential backoff, delayed/scheduled jobs, a dead letter queue, and a monitoring stats endpoint.

## Architecture

```
┌─────────────┐       ┌─────────────┐       ┌─────────────┐
│   Client     │──────▶│  FastAPI     │──────▶│   Redis     │
│  (HTTP)      │       │  API Server  │       │   Queue     │
└─────────────┘       └──────┬──────┘       └──────┬──────┘
                             │                      │
                             │                      ▼
                      ┌──────▼──────┐       ┌─────────────┐
                      │ PostgreSQL   │◀──────│   Worker    │
                      │ (Job Store)  │       │  (Consumer) │
                      └─────────────┘       └─────────────┘
```

- **API Server** — Accepts job submissions, queries, cancellations
- **Redis** — Priority queue (sorted set) for fast enqueue/dequeue
- **Worker** — Separate process that polls Redis, executes jobs, handles retries
- **PostgreSQL** — Persistent storage for job state, results, and history

## Features

- REST API with automatic OpenAPI/Swagger docs
- Priority-based job queue (higher priority = processed first)
- Scheduled/delayed jobs (run at a future time)
- Retry with exponential backoff (2s, 4s, 8s, ...)
- Dead letter queue for permanently failed jobs
- Stats/monitoring endpoint
- Graceful worker shutdown (finishes current job on SIGTERM)
- Dockerized — one command to run everything
- Sample task handlers: image resizing, CSV report generation, data cleanup

## Tech Stack

- Python 3.12
- FastAPI + Uvicorn
- SQLAlchemy (async) + Alembic
- Redis 7
- PostgreSQL 16
- Docker + Docker Compose

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and Docker Compose installed

### Run

```bash
# Clone the repo
git clone <your-repo-url>
cd task-scheduler

# Start all services
docker-compose up --build
```

The API will be available at **http://localhost:8000**

Swagger docs at **http://localhost:8000/docs**

### Stop

```bash
docker-compose down
```

To also remove the database volume:

```bash
docker-compose down -v
```

## API Endpoints

### Health Check

```
GET /
```

### Jobs

```
POST   /api/jobs              Create a new job
GET    /api/jobs              List jobs (filter by status, type; paginated)
GET    /api/jobs/{id}         Get job details
DELETE /api/jobs/{id}         Cancel a pending/queued job
```

### Dead Letter Queue

```
GET    /api/dlq               List permanently failed jobs
POST   /api/dlq/{id}/retry    Re-enqueue a dead job
```

### Stats

```
GET    /api/stats             Job counts by status, avg processing time, throughput
```

## Usage Examples

### Create a job

```bash
curl -X POST http://localhost:8000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "type": "resize_image",
    "payload": {"width": 200, "height": 150, "color": "red"},
    "priority": 5
  }'
```

### Create a scheduled job

```bash
curl -X POST http://localhost:8000/api/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "type": "generate_report",
    "payload": {"report_name": "daily_sales"},
    "run_at": "2026-03-24T09:00:00Z"
  }'
```

### List all jobs

```bash
curl http://localhost:8000/api/jobs
```

### Filter by status

```bash
curl http://localhost:8000/api/jobs?status=completed
```

### Check stats

```bash
curl http://localhost:8000/api/stats
```

## Available Job Types

| Type | Description | Payload Fields |
|------|-------------|----------------|
| `resize_image` | Resize an image to target dimensions | `width`, `height`, `color` (optional) |
| `generate_report` | Generate a CSV report | `data` (optional), `report_name` (optional) |
| `data_cleanup` | Clean/normalize records | `records` (optional), `operations` (optional) |

## Running Tests

```bash
# Install test dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v
```

## Project Structure

```
task-scheduler/
├── docker-compose.yml          # All services (API, worker, Redis, Postgres)
├── Dockerfile
├── requirements.txt
├── alembic/                    # Database migrations
│   ├── env.py
│   └── versions/
├── app/
│   ├── main.py                 # FastAPI app
│   ├── config.py               # Settings from env vars
│   ├── database.py             # SQLAlchemy setup
│   ├── api/routes/             # API endpoint handlers
│   │   ├── jobs.py
│   │   ├── dlq.py
│   │   └── stats.py
│   ├── models/job.py           # SQLAlchemy Job model
│   ├── schemas/job.py          # Pydantic schemas
│   ├── services/
│   │   ├── queue.py            # Redis queue operations
│   │   └── job_service.py      # Business logic
│   ├── worker/
│   │   ├── worker.py           # Worker loop + graceful shutdown
│   │   ├── handlers.py         # Handler registry
│   │   └── retry.py            # Exponential backoff
│   └── tasks/                  # Task implementations
│       ├── image_resize.py
│       ├── report_gen.py
│       └── data_cleanup.py
└── tests/
    ├── test_jobs_api.py
    └── test_worker.py
```

## License

MIT
