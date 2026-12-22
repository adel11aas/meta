from typing import Any, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from fastapi import Request

from app.models import AuditLog


def log_audit(
    db: Session,
    *,
    user_id: Optional[UUID],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    previous_values: Optional[dict] = None,
    new_values: Optional[dict] = None,
    result: str = "success",
    request: Optional[Request] = None,
    metadata: Optional[dict] = None,
):
    ip = None
    if request:
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else None)
        if ip and "," in ip:
            ip = ip.split(",")[0].strip()
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else None,
        ip_address=ip,
        previous_values=previous_values or {},
        new_values=new_values or {},
        result=result,
        metadata_json=metadata or {},
    )
    db.add(entry)
    return entry
