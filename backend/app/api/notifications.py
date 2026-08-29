from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import datetime

from app.db.database import get_db
from app.db.models import Notification, Patient
from app.schemas.schemas import NotificationRequest, NotificationResponse
from app.core.websockets import ws_manager
from app.services.notifications import notification_service

router = APIRouter()

def trigger_external_sms_provider(phone: str, message: str, notif_type: str):
    """
    Placeholder helper for Twilio / WhatsApp Cloud Business API integration.
    In production, this would make an outbound HTTP request to:
    - https://api.twilio.com/2010-04-01/Accounts/{AccountSid}/Messages.json
    - https://graph.facebook.com/v17.0/{phone-number-id}/messages
    """
    print(f"[SMS GATEWAY INTEGRATION] Outbound to {phone} ({notif_type}): {message}")

@router.post("/notifications", response_model=NotificationResponse)
async def create_notification(req: NotificationRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Validate type
    valid_types = ["APPOINTMENT_CONFIRMED", "QUEUE_APPROACHING", "TOKEN_CALLED", "DELAY", "EMERGENCY"]
    if req.type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid notification type. Must be one of: {valid_types}")

    # Create notification
    notif = Notification(
        patient_id=req.patient_id,
        type=req.type,
        message=req.message,
        status="SENT"
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)

    await notification_service.publish(p, notif)

    return NotificationResponse(
        id=notif.id,
        patient_id=notif.patient_id,
        type=notif.type,
        message=notif.message,
        status=notif.status,
        created_at=notif.created_at
    )

@router.get("/notifications/{patient_id}", response_model=List[NotificationResponse])
def get_patient_notifications(patient_id: int, db: Session = Depends(get_db)):
    notifs = db.query(Notification).filter(Notification.patient_id == patient_id).order_by(Notification.created_at.desc()).all()
    return notifs
