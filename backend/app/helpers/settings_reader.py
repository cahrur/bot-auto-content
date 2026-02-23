"""
Helper to read app_settings from database.

Falls back to environment variables if DB value is empty.
"""

from typing import Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.app_setting import AppSetting

_env_settings = get_settings()


async def get_app_setting(db: AsyncSession, key: str, fallback: Optional[str] = None) -> str:
    """Get a single setting from DB, falling back to env var or default."""
    result = await db.execute(select(AppSetting).where(AppSetting.key == key))
    setting = result.scalar_one_or_none()
    if setting and setting.value:
        return setting.value
    # Fallback to environment variable
    env_val = getattr(_env_settings, key, None)
    if env_val:
        return str(env_val)
    return fallback or ""


async def get_fb_settings(db: AsyncSession) -> Dict[str, str]:
    """Get all Facebook-related settings from DB."""
    return {
        "app_id": await get_app_setting(db, "FB_APP_ID"),
        "app_secret": await get_app_setting(db, "FB_APP_SECRET"),
        "redirect_uri": await get_app_setting(db, "FB_REDIRECT_URI", "http://localhost:8000/api/v1/facebook/callback"),
        "graph_version": await get_app_setting(db, "FB_GRAPH_VERSION", "v21.0"),
    }


async def get_ai_settings(db: AsyncSession) -> Dict[str, str]:
    """Get all AI-related settings from DB."""
    return {
        "base_url": await get_app_setting(db, "AI_BASE_URL", "https://api.openai.com/v1"),
        "api_key": await get_app_setting(db, "AI_API_KEY"),
        "model": await get_app_setting(db, "AI_MODEL", "gpt-4o-mini"),
        "max_tokens": await get_app_setting(db, "AI_MAX_TOKENS", "2000"),
        "temperature": await get_app_setting(db, "AI_TEMPERATURE", "0.7"),
    }
