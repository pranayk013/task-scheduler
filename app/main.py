from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import dlq, jobs, stats
from app.services.queue import close_redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await close_redis()


app = FastAPI(
    title="Task Scheduler API",
    description="A background job queue and task scheduler with retry logic, "
    "priority queues, and dead letter queue support.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(jobs.router)
app.include_router(dlq.router)
app.include_router(stats.router)


@app.get("/", tags=["health"])
async def health_check():
    return {"status": "ok", "service": "task-scheduler"}
