import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DEAD = "dead"
    CANCELLED = "cancelled"


class JobType(str, Enum):
    RESIZE_IMAGE = "resize_image"
    GENERATE_REPORT = "generate_report"
    DATA_CLEANUP = "data_cleanup"


class JobCreate(BaseModel):
    type: JobType
    payload: dict = Field(default_factory=dict)
    priority: int = Field(default=0, ge=0, le=10)
    max_retries: int = Field(default=3, ge=0, le=10)
    run_at: datetime | None = Field(
        default=None,
        description="Schedule the job for a future time (UTC). If null, runs immediately.",
    )


class JobResponse(BaseModel):
    id: uuid.UUID
    type: str
    payload: dict
    status: JobStatus
    priority: int
    attempts: int
    max_retries: int
    run_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    error: str | None
    result: dict | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
    page: int
    per_page: int


class StatsResponse(BaseModel):
    total_jobs: int
    by_status: dict[str, int]
    avg_processing_seconds: float | None
    jobs_last_hour: int
