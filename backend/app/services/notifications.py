from dataclasses import dataclass
from typing import Protocol

from app.core.websockets import ws_manager
from app.db.models import Notification, Patient


class NotificationProvider(Protocol):
    def send(self, patient: Patient, notification: Notification) -> None:
        """Deliver a notification through an external channel when configured."""


@dataclass
class InAppNotificationProvider:
    """MVP provider; persistence and WebSocket delivery are the app channel."""

    def send(self, patient: Patient, notification: Notification) -> None:
        return None


@dataclass
class ConsoleExternalProvider:
    """Adapter seam for WhatsApp Cloud API or Twilio credentials later."""

    def send(self, patient: Patient, notification: Notification) -> None:
        print(f"[EXTERNAL NOTIFICATION STUB] {patient.phone}: {notification.message}")


class NotificationService:
    def __init__(self, provider: NotificationProvider | None = None):
        self.provider = provider or InAppNotificationProvider()

    async def publish(self, patient: Patient, notification: Notification) -> None:
        self.provider.send(patient, notification)
        await ws_manager.broadcast({
            "type": "NOTIFICATION_CREATED",
            "patient_id": patient.id,
            "token_id": patient.token_id,
            "notification": {
                "id": notification.id,
                "type": notification.type,
                "message": notification.message,
                "status": notification.status,
                "created_at": notification.created_at.isoformat() if notification.created_at else None,
            },
        })


notification_service = NotificationService()