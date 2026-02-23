"""
Audit Service — logs sensitive actions to the audit_logs table.

Single Responsibility: Only handles creating immutable audit records.
"""

from typing import Any, Dict, Optional

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


async def log_action(
    db: AsyncSession,
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[int] = None,
    user_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    request: Optional[Request] = None,
) -> None:
    """
    Create an immutable audit log entry.

    Args:
        db: Async database session.
        action: Action name, e.g. "login", "draft.create", "settings.update".
        resource_type: Type of resource, e.g. "user", "draft_post", "schedule".
        resource_id: ID of the affected resource.
        user_id: ID of the user who performed the action.
        details: Additional context (JSON-serializable dict).
        request: FastAPI Request object for IP/User-Agent extraction.
    """
    ip_address = None
    user_agent = None

    if request:
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent", "")[:500]

    entry = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(entry)
