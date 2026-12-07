"""
YANTRAASTRA Notification Service
Manages In-App notification generation, preference resolution, read-state tracking,
and multi-tenant scoped delivery.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional

from backend.extensions import db
from backend.models.notification import Notification
from backend.models.auth import User, Role
from backend.errors.handlers import BadRequestError, NotFoundError


class NotificationService:
    @staticmethod
    def get_provider_status() -> Dict[str, Any]:
        """Returns operational status of the active In-App notification system."""
        return {
            "in_app": {
                "status": "Active",
                "configured": True,
                "label": "In-App Notification Feed",
                "details": "Real-time In-App Alert Feed & Notification Drawer",
            },
        }

    @staticmethod
    def create_notification(
        channel: str,
        recipient: str,
        message: str,
        alert_id: Optional[int] = None,
        user_id: Optional[int] = None,
        event_type: str = "ALERT_TRIGGERED",
    ) -> Notification:
        """Creates and persists an In-App notification record."""
        ch = (channel or Notification.CHANNEL_IN_APP).upper().strip()
        if ch != Notification.CHANNEL_IN_APP:
            raise BadRequestError("Only IN_APP notifications are supported.")
        if not recipient or not recipient.strip():
            raise BadRequestError("Recipient is required.")
        if not message or not message.strip():
            raise BadRequestError("Message is required.")

        notif = Notification(
            channel=Notification.CHANNEL_IN_APP,
            recipient=recipient.strip(),
            message=message.strip(),
            alert_id=alert_id,
            user_id=user_id,
            state=Notification.STATE_DELIVERED,
            error_message=None,
            event_type=event_type,
            is_read=False,
            sent_at=datetime.utcnow(),
        )
        db.session.add(notif)
        db.session.commit()
        return notif

    @staticmethod
    def send_test_notification(
        channels: Optional[List[str]] = None,
        recipient_email: Optional[str] = None,
        recipient_phone: Optional[str] = None,
        message: str = "YANTRAASTRA In-App Test Notification",
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Administrator test notification handler for In-App delivery."""
        if not message or not message.strip():
            raise BadRequestError("Notification message content is required.")

        recip = recipient_email or (f"User #{user_id}" if user_id else "IN_APP_CONSOLE")
        notif = NotificationService.create_notification(
            channel=Notification.CHANNEL_IN_APP,
            recipient=recip,
            message=message.strip(),
            user_id=user_id,
            event_type="ADMIN_TEST_NOTIFICATION",
        )
        results = [
            {
                "channel": Notification.CHANNEL_IN_APP,
                "state": notif.state,
                "error_message": None,
                "notification": notif.to_dict(),
            }
        ]
        return {
            "channels_tested": [Notification.CHANNEL_IN_APP],
            "results": results,
            "message": "In-App test notification delivered successfully.",
        }

    @staticmethod
    def _resolve_target_users(machine) -> List[User]:
        users: List[User] = []
        plant = getattr(machine, "plant", None)
        if plant:
            users = list(plant.assigned_users.filter_by(is_active=True).all())
            if not users and plant.company_id:
                users = User.query.filter_by(company_id=plant.company_id, is_active=True).all()

        if not users:
            admin_role = Role.query.filter_by(name=Role.ADMIN).first()
            if admin_role:
                users = User.query.filter_by(role_id=admin_role.id, is_active=True).all()
        return users

    @staticmethod
    def dispatch_alert_notifications(alert, machine) -> List[Notification]:
        """
        Generates clear In-App notifications for active users in the machine's plant/company.
        """
        severity = (alert.severity or "INFO").upper()
        alert_state = (alert.alert_state or "").upper()
        users = NotificationService._resolve_target_users(machine)

        created_notifs: List[Notification] = []
        for user in users:
            prefs = user.notification_preferences or {}
            ch_prefs = prefs.get("channels", {})
            event_prefs = prefs.get("events", {})

            if ch_prefs.get("in_app") is False:
                continue
            if severity in ("CRITICAL", "EMERGENCY") and event_prefs.get("critical_risk") is False:
                continue
            if alert_state == "OVERDUE" and event_prefs.get("maintenance_exceeded") is False:
                continue

            recip = user.email or user.full_name or f"User #{user.id}"
            notif = NotificationService.create_notification(
                channel=Notification.CHANNEL_IN_APP,
                recipient=recip,
                message=alert.message,
                alert_id=alert.id,
                user_id=user.id,
                event_type=f"ALERT_{severity}",
            )
            created_notifs.append(notif)

        return created_notifs

    @staticmethod
    def dispatch_recovery_notification(machine, summary_message: str) -> List[Notification]:
        """Creates an informational In-App notification when a machine returns to GREEN."""
        users = NotificationService._resolve_target_users(machine)
        created_notifs: List[Notification] = []
        for user in users:
            prefs = user.notification_preferences or {}
            if prefs.get("channels", {}).get("in_app") is False:
                continue
            recip = user.email or user.full_name or f"User #{user.id}"
            notif = NotificationService.create_notification(
                channel=Notification.CHANNEL_IN_APP,
                recipient=recip,
                message=summary_message,
                alert_id=None,
                user_id=user.id,
                event_type="MACHINE_RECOVERED",
            )
            created_notifs.append(notif)
        return created_notifs

    @staticmethod
    def _apply_scope(query, company_id: Optional[int] = None, user_id: Optional[int] = None):
        if user_id is not None:
            query = query.filter(Notification.user_id == user_id)
        elif company_id is not None:
            company_user_ids = db.session.query(User.id).filter_by(company_id=company_id)
            query = query.filter(Notification.user_id.in_(company_user_ids))
        return query

    @staticmethod
    def get_notifications_query(
        channel: Optional[str] = Notification.CHANNEL_IN_APP,
        state: Optional[str] = None,
        alert_id: Optional[int] = None,
        user_id: Optional[int] = None,
        is_read: Optional[bool] = None,
        company_id: Optional[int] = None,
    ):
        query = Notification.query
        query = NotificationService._apply_scope(query, company_id=company_id, user_id=user_id)
        if channel:
            query = query.filter(Notification.channel == channel.upper())
        if state:
            query = query.filter(Notification.state == state.upper())
        if alert_id is not None:
            query = query.filter(Notification.alert_id == alert_id)
        if is_read is not None:
            query = query.filter(Notification.is_read == is_read)
        return query.order_by(Notification.created_at.desc())

    @staticmethod
    def mark_as_read(notification_id: int, user_id: Optional[int] = None, company_id: Optional[int] = None) -> Notification:
        notif = db.session.get(Notification, notification_id)
        if not notif:
            raise NotFoundError(f"Notification {notification_id} not found.")
        if company_id is not None and notif.user and notif.user.company_id != company_id:
            raise NotFoundError(f"Notification {notification_id} not found.")
        if user_id is not None and notif.user_id != user_id:
            raise NotFoundError(f"Notification {notification_id} not found.")
        notif.is_read = True
        notif.read_at = datetime.utcnow()
        db.session.commit()
        return notif

    @staticmethod
    def mark_all_read(user_id: Optional[int] = None, company_id: Optional[int] = None) -> int:
        query = Notification.query.filter(
            Notification.is_read == False,
            Notification.channel == Notification.CHANNEL_IN_APP,
        )
        query = NotificationService._apply_scope(query, company_id=company_id, user_id=user_id)
        count = query.update({"is_read": True, "read_at": datetime.utcnow()}, synchronize_session=False)
        db.session.commit()
        return count

    @staticmethod
    def get_unread_count(user_id: Optional[int] = None, company_id: Optional[int] = None) -> int:
        query = Notification.query.filter(
            Notification.is_read == False,
            Notification.channel == Notification.CHANNEL_IN_APP,
        )
        query = NotificationService._apply_scope(query, company_id=company_id, user_id=user_id)
        return query.count()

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
