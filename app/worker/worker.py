import asyncio
import logging
import signal
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.models.job import Job
from app.services.queue import (
    close_redis,
    dequeue_job,
    promote_delayed_jobs,
)
from app.worker.handlers import get_handler
from app.worker.retry import schedule_retry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("worker")

shutdown_event = asyncio.Event()


def handle_shutdown(sig: signal.Signals) -> None:
    logger.info("Received %s — finishing current job then shutting down...", sig.name)
    shutdown_event.set()


async def process_job(db: AsyncSession, job: Job) -> None:
    handler = get_handler(job.type)
    if handler is None:
        logger.error("No handler registered for job type: %s", job.type)
        job.status = "failed"
        job.error = f"Unknown job type: {job.type}"
        await db.commit()
        return

    job.status = "processing"
    job.started_at = datetime.now(timezone.utc)
    job.attempts += 1
    await db.commit()

    try:
        result = await handler(job.payload)
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        job.result = result
        job.error = None
        await db.commit()
        logger.info("Job %s completed successfully", job.id)
    except Exception as exc:
        logger.error("Job %s failed (attempt %d): %s", job.id, job.attempts, exc)
        job.error = str(exc)

        if job.attempts < job.max_retries:
            job.status = "queued"
            await db.commit()
            await schedule_retry(job.id, job.attempts)
            logger.info(
                "Job %s scheduled for retry (attempt %d/%d)",
                job.id,
                job.attempts,
                job.max_retries,
            )
        else:
            job.status = "dead"
            await db.commit()
            logger.warning(
                "Job %s moved to dead letter queue after %d attempts",
                job.id,
                job.attempts,
            )


async def worker_loop() -> None:
    logger.info("Worker started — waiting for jobs...")

    while not shutdown_event.is_set():
        promoted = await promote_delayed_jobs()
        if promoted:
            logger.info("Promoted %d delayed job(s) to main queue", len(promoted))

        job_id_str = await dequeue_job()

        if job_id_str is None:
            await asyncio.sleep(1)
            continue

        job_id = uuid.UUID(job_id_str)
        logger.info("Picked up job %s", job_id)

        async with async_session() as db:
            result = await db.execute(select(Job).where(Job.id == job_id))
            job = result.scalar_one_or_none()

            if job is None:
                logger.warning("Job %s not found in database — skipping", job_id)
                continue

            if job.status == "cancelled":
                logger.info("Job %s was cancelled — skipping", job_id)
                continue

            await process_job(db, job)

    logger.info("Worker shut down gracefully")


def main() -> None:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, handle_shutdown, sig)

    try:
        loop.run_until_complete(worker_loop())
    finally:
        loop.run_until_complete(close_redis())
        loop.close()


if __name__ == "__main__":
    main()
