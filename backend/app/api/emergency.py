import sys
import os
import qrcode
import io
import base64
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import datetime

from app.db.database import get_db
from app.db.models import Department, Doctor, Patient, QueueItem, Queue, EmergencyEvent, Notification
from app.schemas.schemas import EmergencyRequest
from app.core.websockets import ws_manager

router = APIRouter()

class EmergencyEventRequest(BaseModel):
    assistant_id: Optional[int] = None
    description: str
    severity: str = "HIGH"

def generate_qr_base64(data: str) -> str:
    qr = qrcode.QRCode(version=1, box_size=4, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("utf-8")

@router.post("/emergency/alert")
async def trigger_emergency_alert(req: EmergencyRequest, db: Session = Depends(get_db)):
    dept = db.query(Department).filter(Department.id == req.department_id).first()
    if not dept:
        # Fallback to Cardio or General OPD
        dept = db.query(Department).filter(Department.code == "OPD_CARDIO").first()

    # Generate Emergency Token
    last_p = db.query(Patient).order_by(Patient.id.desc()).first()
    next_num = (last_p.id + 1001) if last_p else 1001
    token_str = f"EMG-{next_num}"

    qr_url = generate_qr_base64(f"FLOWCARE:EMERGENCY:{token_str}:{req.patient_name}")

    patient = Patient(
        token_id=token_str,
        full_name=req.patient_name,
        age=req.age,
        gender="Emergency",
        phone=req.phone,
        stage="WAITING_DOCTOR",
        triage_priority=1, # 1: Critical Emergency
        triage_reason=req.triage_reason,
        current_department_id=dept.id if dept else 1,
        qr_code_str=qr_url,
        emergency_flag=True
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    # Queue item position 1 priority score high
    qi = QueueItem(
        patient_id=patient.id,
        department_id=dept.id if dept else 1,
        stage="WAITING_DOCTOR",
        position=1,
        status="WAITING",
        estimated_wait_mins=0.0,
        priority_score=999.0
    )
    db.add(qi)

    # Insert into Queue table too
    q = Queue(
        department_id=dept.id if dept else 1,
        patient_id=patient.id,
        status="WAITING",
        estimated_wait_mins=0.0,
        priority_score=999.0
    )
    db.add(q)
    db.commit()

    # Notify all other patients in this department of a delay
    other_queues = db.query(Queue).filter(
        Queue.department_id == dept.id,
        Queue.status == "WAITING",
        Queue.patient_id != patient.id
    ).all()
    for oq in other_queues:
        oq.estimated_wait_mins += 15.0  # Increment wait time
        # Send delay notification
        notif = Notification(
            patient_id=oq.patient_id,
            type="DELAY",
            message=f"Queue shift: Critical emergency patient being served first. Your wait time increased by ~15 min."
        )
        db.add(notif)
    
    db.commit()

    # Broadcast emergency banner to all connected role dashboards!
    await ws_manager.broadcast({
        "type": "EMERGENCY_BROADCAST",
        "title": "🚨 RED ALERT: CRITICAL EMERGENCY PATIENT ARRIVED",
        "token_id": patient.token_id,
        "patient_name": patient.full_name,
        "location": dept.name if dept else "Emergency Room",
        "triage_reason": req.triage_reason,
        "message": f"Patient {patient.token_id} ({patient.full_name}) assigned Priority 1. Immediate medical attention required!"
    })

    return {
        "success": True,
        "token_id": patient.token_id,
        "patient_name": patient.full_name,
        "message": "Emergency alert broadcasted. Queue override activated."
    }

@router.post("/emergency")
async def create_emergency_event(req: EmergencyEventRequest, db: Session = Depends(get_db)):
    # 1. Create Emergency Event
    event = EmergencyEvent(
        assistant_id=req.assistant_id,
        description=req.description,
        severity=req.severity
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    # 2. Recalculate affected queues in OPD (all patients waiting in OPD have wait time increased)
    opd_depts = db.query(Department).filter(Department.dept_type == "OPD").all()
    affected_count = 0
    for dept in opd_depts:
        queues = db.query(Queue).filter(
            Queue.department_id == dept.id,
            Queue.status == "WAITING"
        ).all()
        for q in queues:
            q.estimated_wait_mins += 12.0 # delay of 12 minutes
            affected_count += 1
            
            # 3. Create Patient Notifications
            notif = Notification(
                patient_id=q.patient_id,
                    type="EMERGENCY",
                    message=f"Emergency event in progress ({req.description}). Expect approximately 12 minutes of additional wait."
            )
            db.add(notif)
            
            # Send notification to websocket too
            await ws_manager.broadcast({
                "type": "DELAY",
                "message": notif.message,
                "token_id": q.patient.token_id if q.patient else None
            })

    db.commit()

    # 4. Notify Admin & Broadcast WebSocket event
    await ws_manager.broadcast({
        "type": "EMERGENCY_TRIGGERED",
        "message": f"🚨 EMERGENCY TRIGGERED: {req.description} (Severity: {req.severity})",
        "severity": req.severity,
        "description": req.description
    })

    # WAITING_TIME_UPDATED broadcast
    await ws_manager.broadcast({
        "type": "WAITING_TIME_UPDATED",
        "message": "Waiting times recalculated across all OPD departments."
    })

    return {
        "success": True,
        "event_id": event.id,
        "severity": event.severity,
        "affected_queues_count": affected_count,
        "message": "Emergency event logged. Delayed notifications dispatched."
    }
