import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.job import (
    JobCreate,
    JobListResponse,
    JobResponse,
    JobStatus,
    JobType,
)
from app.services import job_service

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(
    data: JobCreate, db: AsyncSession = Depends(get_db)
):
    job = await job_service.create_job(db, data)
    return job


@router.get("", response_model=JobListResponse)
async def list_jobs(
    status: JobStatus | None = None,
    type: JobType | None = None,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    jobs, total = await job_service.list_jobs(
        db,
        status=status.value if status else None,
        job_type=type.value if type else None,
        page=page,
        per_page=per_page,
    )
    return JobListResponse(jobs=jobs, total=total, page=page, per_page=per_page)


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    job = await job_service.get_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/{job_id}", response_model=JobResponse)
async def cancel_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    job = await job_service.cancel_job(db, job_id)
    if job is None:
        raise HTTPException(
            status_code=400,
            detail="Job not found or cannot be cancelled (only pending/queued jobs can be cancelled)",
        )
    return job
