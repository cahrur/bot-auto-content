"""Log schemas — publish logs and audit logs (read-only)."""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel

from app.models.publish_job import JobStatus


class PublishLogResponse(BaseModel):
    id: int
    job_id: int
    fb_post_id: Optional[str]
    request_payload_json: Optional[Dict[str, Any]]
    response_json: Optional[Dict[str, Any]]
    http_status: Optional[int]
    latency_ms: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class PublishJobResponse(BaseModel):
    id: int
    schedule_id: int
    idempotency_key: str
    status: JobStatus
    attempt_count: int
    max_attempts: int
    next_retry_at: Optional[datetime]
    last_error: Optional[str]
    celery_task_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: Optional[int]
    details: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    request_id: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
