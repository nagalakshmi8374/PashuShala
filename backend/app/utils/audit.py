from app.extensions import db


def log_audit(
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    actor_id: str | None = None,
    actor_role: str | None = None,
    previous_value: dict | None = None,
    new_value: dict | None = None,
    reason: str | None = None,
    ip_address: str | None = None,
):
    from app.models.admin import AuditLog
    entry = AuditLog(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else None,
        previous_value=previous_value,
        new_value=new_value,
        reason=reason,
        ip_address=ip_address,
    )
    db.session.add(entry)
    return entry
