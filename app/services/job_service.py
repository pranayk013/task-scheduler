import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.schemas.job import JobCreate, JobStatus
from app.services.queue import (
    enqueue_delayed_job,
    enqueue_job,
    remove_from_queue,
)


async def create_job(db: AsyncSession, data: JobCreate) -> Job:
    job = Job(
        type=data.type.value,
        payload=data.payload,
        priority=data.priority,
        max_retries=data.max_retries,
        run_at=data.run_at,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    if data.run_at and data.run_at > datetime.now(timezone.utc):
        job.status = "queued"
        await db.commit()
        await enqueue_delayed_job(job.id, data.run_at.timestamp())
    else:
        job.status = "queued"
        await db.commit()
        await enqueue_job(job.id, data.priority)

    return job


async def get_job(db: AsyncSession, job_id: uuid.UUID) -> Job | None:
    return await db.get(Job, job_id)


async def list_jobs(
    db: AsyncSession,
    status: str | None = None,
    job_type: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[Job], int]:
    query = select(Job)
    count_query = select(func.count(Job.id))

    if status:
        query = query.where(Job.status == status)
        count_query = count_query.where(Job.status == status)
    if job_type:
        query = query.where(Job.type == job_type)
        count_query = count_query.where(Job.type == job_type)

    query = query.order_by(Job.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    jobs = list(result.scalars().all())

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    return jobs, total


async def cancel_job(db: AsyncSession, job_id: uuid.UUID) -> Job | None:
    job = await get_job(db, job_id)
    if job is None:
        return None
    if job.status not in ("pending", "queued"):
        return None

    job.status = JobStatus.CANCELLED.value
    await db.commit()
    await remove_from_queue(job_id)
    return job


async def get_dead_jobs(
    db: AsyncSession, page: int = 1, per_page: int = 20
) -> tuple[list[Job], int]:
    return await list_jobs(db, status="dead", page=page, per_page=per_page)


async def retry_dead_job(db: AsyncSession, job_id: uuid.UUID) -> Job | None:
    job = await get_job(db, job_id)
    if job is None or job.status != "dead":
        return None

    job.status = "queued"
    job.attempts = 0
    job.error = None
    await db.commit()
    await enqueue_job(job.id, job.priority)
    return job


async def get_stats(db: AsyncSession) -> dict:
    total_result = await db.execute(select(func.count(Job.id)))
    total = total_result.scalar() or 0

    status_query = select(Job.status, func.count(Job.id)).group_by(Job.status)
    status_result = await db.execute(status_query)
    by_status = {row[0]: row[1] for row in status_result.all()}

    avg_query = select(
        func.avg(
            func.extract("epoch", Job.completed_at)
            - func.extract("epoch", Job.started_at)
        )
    ).where(Job.status == "completed", Job.started_at.is_not(None))
    avg_result = await db.execute(avg_query)
    avg_seconds = avg_result.scalar()

    one_hour_ago = datetime.now(timezone.utc).replace(
        minute=0, second=0, microsecond=0
    )
    hour_query = select(func.count(Job.id)).where(
        Job.created_at >= one_hour_ago
    )
    hour_result = await db.execute(hour_query)
    jobs_last_hour = hour_result.scalar() or 0

    return {
        "total_jobs": total,
        "by_status": by_status,
        "avg_processing_seconds": round(avg_seconds, 2) if avg_seconds else None,
        "jobs_last_hour": jobs_last_hour,
    }
