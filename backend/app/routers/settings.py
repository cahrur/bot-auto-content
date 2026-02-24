"""Settings API — manage app configuration from dashboard."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.app_setting import AppSetting
from app.models.user import UserRole
from app.schemas.settings import SettingOut, SettingUpdate
from app.services.audit_service import log_action

router = APIRouter()


# Default settings to auto-seed
DEFAULT_SETTINGS = [
    {"key": "FB_APP_ID", "label": "Facebook App ID", "group": "facebook", "is_secret": 0, "value": ""},
    {"key": "FB_APP_SECRET", "label": "Facebook App Secret", "group": "facebook", "is_secret": 1, "value": ""},
    {"key": "FB_REDIRECT_URI", "label": "Facebook Redirect URI", "group": "facebook", "is_secret": 0, "value": "http://localhost:8000/api/v1/facebook/callback"},
    {"key": "FB_GRAPH_API_VERSION", "label": "Graph API Version", "group": "facebook", "is_secret": 0, "value": "v21.0"},
    {"key": "AI_BASE_URL", "label": "AI API Base URL", "group": "ai", "is_secret": 0, "value": "https://api.openai.com/v1"},
    {"key": "AI_API_KEY", "label": "AI API Key", "group": "ai", "is_secret": 1, "value": ""},
    {"key": "AI_MODEL", "label": "AI Model", "group": "ai", "is_secret": 0, "value": "gpt-4o-mini"},
    {"key": "MAX_POSTS_PER_PAGE_PER_DAY", "label": "Max Posts/Page/Day", "group": "posting", "is_secret": 0, "value": "3"},
    {"key": "MIN_POST_INTERVAL_MINUTES", "label": "Min Post Interval (min)", "group": "posting", "is_secret": 0, "value": "240"},
    # Auto-Pilot settings
    {"key": "AUTOPILOT_ENABLED", "label": "Enable Auto-Pilot", "group": "autopilot", "is_secret": 0, "value": "false"},
    {"key": "AUTOPILOT_INTERVAL_HOURS", "label": "Check Interval (hours)", "group": "autopilot", "is_secret": 0, "value": "6"},
    {"key": "AUTOPILOT_POSTS_PER_DAY", "label": "Posts Per Day", "group": "autopilot", "is_secret": 0, "value": "6"},
    {"key": "AUTOPILOT_TIME_SLOTS", "label": "Posting Time Slots (HH:MM, WIB)", "group": "autopilot", "is_secret": 0, "value": "07:00,09:00,12:00,15:00,18:00,20:00"},
    {"key": "AUTOPILOT_AUTO_APPROVE", "label": "Auto-Approve Drafts", "group": "autopilot", "is_secret": 0, "value": "true"},
]


@router.get("", response_model=List[SettingOut])
async def get_settings(
    group: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_role(UserRole.OWNER)),
):
    """Get all settings. Owner only."""
    # Auto-seed any missing defaults
    result = await db.execute(select(AppSetting))
    existing = result.scalars().all()
    existing_keys = {s.key for s in existing}

    new_keys_added = False
    for s in DEFAULT_SETTINGS:
        if s["key"] not in existing_keys:
            db.add(AppSetting(**s))
            new_keys_added = True

    if new_keys_added:
        await db.commit()
        result = await db.execute(select(AppSetting))
        existing = result.scalars().all()

    # Keys to hide from UI (hardcoded in ai_service.py)
    HIDDEN_KEYS = {"AI_MAX_TOKENS", "AI_TEMPERATURE"}

    settings = []
    for s in existing:
        if s.key in HIDDEN_KEYS:
            continue
        val = s.value
        if s.is_secret and val:
            val = val[:4] + "****" + val[-4:] if len(val) > 8 else "****"
        settings.append(SettingOut(key=s.key, value=val, label=s.label, group=s.group, is_secret=s.is_secret))

    if group:
        settings = [s for s in settings if s.group == group]

    return settings


@router.put("", response_model=dict)
async def update_settings(
    updates: List[SettingUpdate],
    request: Request,
    db: AsyncSession = Depends(get_db),
    _user=Depends(require_role(UserRole.OWNER)),
):
    """Update one or more settings. Owner only."""
    updated = 0
    for u in updates:
        result = await db.execute(select(AppSetting).where(AppSetting.key == u.key))
        setting = result.scalar_one_or_none()
        if setting:
            # Skip if secret value is masked (user didn't change it)
            if setting.is_secret and u.value and "****" in u.value:
                continue
            setting.value = u.value
            updated += 1
        else:
            db.add(AppSetting(key=u.key, value=u.value, group="general"))
            updated += 1

    await db.commit()

    if updated:
        await log_action(
            db, action="settings.update", resource_type="app_setting",
            details={"keys_updated": [u.key for u in updates]},
            request=request,
        )

    return {"updated": updated}
