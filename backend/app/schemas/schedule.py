"""Schedule schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.post_schedule import ScheduleStatus


class ScheduleCreate(BaseModel):
    draft_id: int
    publish_at: datetime
    timezone: str = Field(default="Asia/Jakarta", max_length=50)


class ScheduleUpdate(BaseModel):
    publish_at: Optional[datetime] = None
    timezone: Optional[str] = None
    status: Optional[ScheduleStatus] = None


class ScheduleResponse(BaseModel):
    id: int
    draft_id: int
    publish_at: datetime
    timezone: str
    max_per_day: int
    spacing_min_minutes: int
    status: ScheduleStatus
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
