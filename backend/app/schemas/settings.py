"""Settings schemas — API response and update models."""

from typing import Optional

from pydantic import BaseModel


class SettingOut(BaseModel):
    key: str
    value: Optional[str] = None
    label: Optional[str] = None
    group: str
    is_secret: int = 0

    class Config:
        from_attributes = True


class SettingUpdate(BaseModel):
    key: str
    value: Optional[str] = None
