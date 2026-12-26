from app.extensions import db


def create_notification(
    user_id: str,
    notif_type: str,
    title: str,
    message: str,
    link: str | None = None,
    metadata: dict | None = None,
    send_email: bool = False,
    send_sms: bool = False,
):
    from app.models.communication import Notification, NotificationDeliveryLog
    notif = Notification(
        user_id=user_id,
        type=notif_type,
        title=title,
        message=message,
        link=link,
        meta=metadata or {},
    )
    db.session.add(notif)
    db.session.flush()

    db.session.add(NotificationDeliveryLog(
        notification_id=notif.id,
        channel="in_app",
        provider="internal",
        status="delivered",
    ))

    if send_email:
        db.session.add(NotificationDeliveryLog(
            notification_id=notif.id,
            channel="email",
            provider="mock",
            status="queued_mock",
        ))
    if send_sms:
        db.session.add(NotificationDeliveryLog(
            notification_id=notif.id,
            channel="sms",
            provider="mock",
            status="queued_mock",
        ))
    return notif
