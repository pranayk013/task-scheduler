import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.job import JobListResponse, JobResponse
from app.services import job_service

router = APIRouter(prefix="/api/dlq", tags=["dead-letter-queue"])


@router.get("", response_model=JobListResponse)
async def list_dead_jobs(
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    jobs, total = await job_service.get_dead_jobs(db, page=page, per_page=per_page)
    return JobListResponse(jobs=jobs, total=total, page=page, per_page=per_page)


@router.post("/{job_id}/retry", response_model=JobResponse)
async def retry_dead_job(
    job_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    job = await job_service.retry_dead_job(db, job_id)
    if job is None:
        raise HTTPException(
            status_code=400,
            detail="Job not found or is not in dead state",
        )
    return job
