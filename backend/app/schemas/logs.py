"""Log schemas — publish logs and audit logs (read-only)."""

from datetime import datetime
from typing import Any, Dict, Optional

from app.models.publish_job import JobStatus
from app.schemas.base import UTCBaseModel


class PublishLogResponse(UTCBaseModel):
    id: int
    job_id: Optional[int]
    fb_post_id: Optional[str]
    request_payload_json: Optional[Dict[str, Any]]
    response_json: Optional[Dict[str, Any]]
    http_status: Optional[int]
    latency_ms: Optional[int]
    created_at: datetime


class PublishJobResponse(UTCBaseModel):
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


class AuditLogResponse(UTCBaseModel):
    id: int
    user_id: Optional[int]
    action: str
    resource_type: str
    resource_id: Optional[int]
    details: Optional[Dict[str, Any]]
    ip_address: Optional[str]
    request_id: Optional[str]
    created_at: datetime
