"""Shared Pydantic base for all API response schemas."""

from datetime import datetime, timezone

from pydantic import BaseModel, model_serializer


def _ensure_utc_z(v):
    """Ensure datetime is serialized as UTC ISO string with Z suffix."""
    if v is None:
        return None
    if isinstance(v, datetime):
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        return v.isoformat().replace("+00:00", "Z")
    return v


class UTCBaseModel(BaseModel):
    """Base model that always emits datetime fields with trailing Z (UTC)."""

    model_config = {"from_attributes": True}

    def model_post_init(self, __context):
        """Ensure all datetime fields carry UTC tzinfo."""
        for field_name, field_info in self.model_fields.items():
            val = getattr(self, field_name, None)
            if isinstance(val, datetime) and val.tzinfo is None:
                object.__setattr__(self, field_name, val.replace(tzinfo=timezone.utc))
