"""Schedule schemas."""

from datetime import datetime
from typing import Optional

from pydantic import Field

from app.models.post_schedule import ScheduleStatus
from app.schemas.base import UTCBaseModel


class ScheduleCreate(UTCBaseModel):
    draft_id: int
    publish_at: datetime
    timezone: str = Field(default="Asia/Jakarta", max_length=50)


class ScheduleUpdate(UTCBaseModel):
    publish_at: Optional[datetime] = None
    timezone: Optional[str] = None
    status: Optional[ScheduleStatus] = None


class ScheduleResponse(UTCBaseModel):
    id: int
    draft_id: int
    publish_at: datetime
    timezone: str
    max_per_day: int
    spacing_min_minutes: int
    status: ScheduleStatus
    created_at: datetime
    updated_at: datetime
