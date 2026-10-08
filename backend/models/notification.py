"""
YANTRAASTRA Notification Model
Provides persistent foundation for alert delivery events across IN_APP, EMAIL, and SMS channels.
Extensible for Phase J provider integration without fabricating external transmissions in Phase G.
"""

from datetime import datetime
from backend.extensions import db


class Notification(db.Model):
    __tablename__ = "notifications"

    CHANNEL_IN_APP = "IN_APP"
    CHANNEL_EMAIL = "EMAIL"
    CHANNEL_SMS = "SMS"

    CHANNELS = [CHANNEL_IN_APP, CHANNEL_EMAIL, CHANNEL_SMS]

    STATE_PENDING = "PENDING"
    STATE_SENT = "SENT"
    STATE_FAILED = "FAILED"

    STATES = [STATE_PENDING, STATE_SENT, STATE_FAILED]

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    alert_id = db.Column(db.Integer, db.ForeignKey("alerts.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    channel = db.Column(db.String(50), nullable=False, index=True)  # IN_APP, EMAIL, SMS
    state = db.Column(db.String(50), default=STATE_PENDING, nullable=False, index=True)
    recipient = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    sent_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User", foreign_keys=[user_id])

    def to_dict(self):
        return {
            "id": self.id,
            "alert_id": self.alert_id,
            "user_id": self.user_id,
            "channel": self.channel,
            "state": self.state,
            "recipient": self.recipient,
            "message": self.message,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "sent_at": self.sent_at.isoformat() if self.sent_at else None,
        }
