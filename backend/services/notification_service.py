"""
YANTRAASTRA Notification Data Layer Service
Provides persistent logging and delivery dispatch interface for Phase J notification integrations.
Does not perform external SMTP or Twilio network calls in Phase G.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from backend.extensions import db
from backend.models.notification import Notification
from backend.errors.handlers import BadRequestError, NotFoundError


class NotificationService:
    @staticmethod
    def create_notification(
        channel: str,
        recipient: str,
        message: str,
        alert_id: Optional[int] = None,
        user_id: Optional[int] = None,
    ) -> Notification:
        if channel not in Notification.CHANNELS:
            raise BadRequestError(f"Invalid channel '{channel}'. Allowed: {Notification.CHANNELS}")
        if not recipient or not recipient.strip():
            raise BadRequestError("Recipient is required.")
        if not message or not message.strip():
            raise BadRequestError("Message is required.")

        notif = Notification(
            channel=channel,
            recipient=recipient.strip(),
            message=message.strip(),
            alert_id=alert_id,
            user_id=user_id,
            state=Notification.STATE_PENDING,
        )
        db.session.add(notif)
        db.session.commit()
        return notif

    @staticmethod
    def get_notifications_query(
        channel: Optional[str] = None,
        state: Optional[str] = None,
        alert_id: Optional[int] = None,
    ):
        query = Notification.query
        if channel:
            query = query.filter_by(channel=channel)
        if state:
            query = query.filter_by(state=state)
        if alert_id:
            query = query.filter_by(alert_id=alert_id)
        return query.order_by(Notification.created_at.desc())

    @staticmethod
    def mark_sent(notification_id: int) -> Notification:
        notif = db.session.get(Notification, notification_id)
        if not notif:
            raise NotFoundError(f"Notification {notification_id} not found.")
        notif.state = Notification.STATE_SENT
        notif.sent_at = datetime.utcnow()
        db.session.commit()
        return notif

    @staticmethod
    def mark_failed(notification_id: int, error_message: str) -> Notification:
        notif = db.session.get(Notification, notification_id)
        if not notif:
            raise NotFoundError(f"Notification {notification_id} not found.")
        notif.state = Notification.STATE_FAILED
        notif.error_message = error_message
        db.session.commit()
        return notif
