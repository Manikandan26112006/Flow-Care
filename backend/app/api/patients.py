import sys
import os
import random
import datetime
from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

# Add ML path
ml_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ml")
if ml_path not in sys.path:
    sys.path.insert(0, ml_path)

from predictor import flow_predictor
from app.db.database import get_db
from app.db.models import Department, Doctor, Patient, QueueItem, MedicalRecord, Appointment, Token, Queue, Notification, Billing
from app.schemas.schemas import (
    PatientBookRequest, PatientResponse, PatientStageUpdate, PatientTriageUpdate,
    AppointmentResponse, AppointmentCreateRequest
)
from app.core.websockets import ws_manager
from app.services.notifications import notification_service

router = APIRouter()

# QR generation removed for kiosk simplification

def format_patient_response(p: Patient, db: Session) -> PatientResponse:
    dept_name = p.current_department.name if p.current_department else None
    doc_name = p.assigned_doctor.name if p.assigned_doctor else None

    # Calculate queue position & serving token
    q_pos = None
    ahead_count = 0
    est_wait = 0.0
    serving_token = None
    status_msg = "Appointment confirmed"

    if p.current_department_id and p.stage not in ["COMPLETED"]:
        serving_item = db.query(QueueItem).filter(
            QueueItem.department_id == p.current_department_id,
            QueueItem.status == "IN_SERVICE"
        ).first()
        if serving_item and serving_item.patient:
            serving_token = serving_item.patient.token_id

        ahead_count = db.query(QueueItem).filter(
            QueueItem.department_id == p.current_department_id,
            QueueItem.status == "WAITING",
            QueueItem.id < p.id
        ).count()
        q_pos = ahead_count + 1

        dept = p.current_department
        if dept:
            est_wait = flow_predictor.predict_wait_time(
                dept_code=dept.code,
                queue_len=ahead_count,
                active_staff=dept.active_staff,
                triage_priority=p.triage_priority,
                avg_service_time=dept.avg_service_time_mins
            )

        if p.stage == "IN_DOCTOR_CONSULT":
            status_msg = f"Token {p.token_id} is now being called"
        elif q_pos <= 2:
            status_msg = "Your turn is approaching"
        elif q_pos <= 5:
            status_msg = f"Estimated waiting time: {int(est_wait)} min"
        else:
            status_msg = "Please arrive between 4:00–4:30 PM"
    elif p.stage == "COMPLETED":
        status_msg = "Consultation & checkout completed"

    expected_window = "04:00 PM – 04:30 PM"

    return PatientResponse(
        id=p.id,
        token_id=p.token_id,
        full_name=p.full_name,
        age=p.age,
        gender=p.gender,
        phone=p.phone,
        stage=p.stage,
        triage_priority=p.triage_priority,
        booking_date="2026-08-29",
        expected_time_window=expected_window,
        current_department_id=p.current_department_id,
        current_department_name=dept_name,
        assigned_doctor_id=p.assigned_doctor_id,
        assigned_doctor_name=doc_name,
        emergency_flag=p.emergency_flag,
        queue_position=q_pos,
        currently_serving_token=serving_token,
        patients_ahead=ahead_count,
        estimated_wait_mins=est_wait,
        status_message=status_msg,
        created_at=p.created_at
    )

@router.post("/patients/book", response_model=PatientResponse)
async def book_appointment(req: PatientBookRequest, db: Session = Depends(get_db)):
    dept = db.query(Department).filter(Department.id == req.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    # Generate daily sequential integer token (1, 2, 3...) using Token table per date
    today = date.today()
    last_token = db.query(Token).filter(Token.token_date == today).order_by(Token.token_number.desc()).first()
    next_token_num = (last_token.token_number + 1) if last_token else 1

    # Assign doctor if requested or available
    doc = None
    if req.doctor_id:
        doc = db.query(Doctor).filter(Doctor.id == req.doctor_id).first()
    if not doc and dept.dept_type == "OPD":
        doc = db.query(Doctor).filter(Doctor.department_id == dept.id).first()

    patient = Patient(
        token_id=next_token_num,
        full_name=req.full_name,
        age=req.age,
        gender=req.gender,
        phone=req.phone,
        stage="CHECKED_IN",
        triage_priority=req.triage_priority,
        current_department_id=dept.id,
        assigned_doctor_id=doc.id if doc else None,
        emergency_flag=(req.triage_priority == 1)
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    qi = QueueItem(
        patient_id=patient.id,
        department_id=dept.id,
        doctor_id=doc.id if doc else None,
        stage="CHECKED_IN",
        position=1,
        status="WAITING",
        estimated_wait_mins=15.0,
        priority_score=float(5 - req.triage_priority)
    )
    db.add(qi)
    db.commit()

    # Create Token record for today
    token_obj = Token(
        appointment_id=None,
        token_number=next_token_num,
        token_date=today,
        status="ISSUED"
    )
    db.add(token_obj)
    db.commit()
    db.refresh(token_obj)

    # Simulated WhatsApp notification payload
    whatsapp_msg = f"Booking confirmed. Token {patient.token_id} for {patient.full_name}. Arrive 10 minutes before your appointment."
    notification = Notification(
        patient_id=patient.id,
        type="APPOINTMENT_CONFIRMED",
        message=whatsapp_msg,
        status="SENT"
    )
    db.add(notification)
    db.commit()

    # WebSocket Broadcast
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"Appointment confirmed for Token {patient.token_id} ({patient.full_name})",
        "token_id": patient.token_id
    })

    resp = format_patient_response(patient, db)
    # attach simulated whatsapp payload
    resp.simulated_whatsapp = whatsapp_msg
    return resp

@router.get("/patients", response_model=List[PatientResponse])
def list_patients(stage: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Patient)
    if stage:
        query = query.filter(Patient.stage == stage)
    patients = query.order_by(Patient.triage_priority.asc(), Patient.id.desc()).all()
    return [format_patient_response(p, db) for p in patients]

@router.get("/patients/lookup/{token_or_id}", response_model=PatientResponse)
def lookup_patient(token_or_id: str, db: Session = Depends(get_db)):
    p = None
    if token_or_id.isdigit():
        num = int(token_or_id)
        p = db.query(Patient).filter((Patient.id == num) | (Patient.token_id == num)).first()
    if not p:
        # fallback to name search
        p = db.query(Patient).filter(Patient.full_name.ilike(f"%{token_or_id.strip()}%") ).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")
    return format_patient_response(p, db)

@router.post("/patients/stage", response_model=PatientResponse)
async def update_patient_stage(req: PatientStageUpdate, db: Session = Depends(get_db)):
    import traceback
    try:
        p = db.query(Patient).filter(Patient.id == req.patient_id).first()
        if not p:
            raise HTTPException(status_code=404, detail="Patient not found")

        p.stage = req.next_stage
        
        if req.assigned_doctor_id:
            p.assigned_doctor_id = req.assigned_doctor_id
        if hasattr(req, 'assigned_lab_id') and getattr(req, 'assigned_lab_id'):
            p.assigned_lab_id = req.assigned_lab_id
            p.current_department_id = req.assigned_lab_id
        
        if req.next_stage == "WAITING_BILLING":
            billing_dept = db.query(Department).filter(Department.code == "BILLING").first()
            if billing_dept:
                p.current_department_id = billing_dept.id
        elif req.next_stage == "WAITING_PHARMACY":
            pharmacy_dept = db.query(Department).filter(Department.code == "PHARMACY").first()
            if pharmacy_dept:
                p.current_department_id = pharmacy_dept.id

        if req.diagnosis or req.lab_tests_ordered or req.prescription_json:
            mr = db.query(MedicalRecord).filter(MedicalRecord.patient_id == p.id).first()
            if not mr:
                mr = MedicalRecord(patient_id=p.id)
                db.add(mr)
            if req.diagnosis:
                mr.diagnosis = req.diagnosis
            if req.lab_tests_ordered:
                mr.lab_tests_ordered = req.lab_tests_ordered
            if req.prescription_json:
                mr.prescription_json = req.prescription_json
            if req.bill_amount:
                mr.total_bill_amount = req.bill_amount
            # If moving to billing, ensure a Billing record exists
            if req.next_stage == "WAITING_BILLING":
                existing_bill = db.query(Billing).filter(Billing.patient_id == p.id, Billing.payment_status == "UNPAID").first()
                bill_amount = mr.total_bill_amount or req.bill_amount or 0.0
                if not existing_bill:
                    new_bill = Billing(patient_id=p.id, appointment_id=None, prescription_id=None, total_amount=bill_amount, payment_status="UNPAID")
                    db.add(new_bill)

        db.commit()
        db.refresh(p)

        await ws_manager.broadcast({
            "type": "QUEUE_UPDATE",
            "message": f"Token {p.token_id} moved to {p.stage}",
            "token_id": p.token_id,
            "stage": p.stage
        })

        return format_patient_response(p, db)
    except Exception as e:
        tb = traceback.format_exc()
        print("[ERROR] update_patient_stage failed:\n", tb)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/patients/triage", response_model=PatientResponse)
async def update_triage(req: PatientTriageUpdate, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    p.triage_priority = req.triage_priority
    # triage_reason field removed
    p.emergency_flag = (req.triage_priority == 1)

    db.commit()
    db.refresh(p)

    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"Token {p.token_id} triage updated to Level {req.triage_priority}",
        "token_id": p.token_id
    })

    return format_patient_response(p, db)

@router.post("/appointments", response_model=AppointmentResponse)
async def create_appointment_endpoint(req: AppointmentCreateRequest, db: Session = Depends(get_db)):
    # 1. Resolve or create patient
    patient = None
    if req.patient_id:
        patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
    
    if not patient:
        if not req.full_name or not req.phone:
            raise HTTPException(status_code=400, detail="full_name and phone required to create a new patient")
        
        # assign a daily token number
        today = date.today()
        last_token = db.query(Token).filter(Token.token_date == today).order_by(Token.token_number.desc()).first()
        next_token_num = (last_token.token_number + 1) if last_token else 1

        patient = Patient(
            token_id=next_token_num,
            full_name=req.full_name,
            age=req.age or 35,
            gender=req.gender or "Other",
            phone=req.phone,
            email=req.email,
            stage="CHECKED_IN",
            triage_priority=4,
            current_department_id=req.department_id,
            assigned_doctor_id=req.doctor_id
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)
    else:
        # Update current department and doctor
        patient.current_department_id = req.department_id
        if req.doctor_id:
            patient.assigned_doctor_id = req.doctor_id

    # 2. Verify Department
    dept = db.query(Department).filter(Department.id == req.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found")

    # 3. Create Appointment
    expected_window = "TBD"
    app_obj = Appointment(
        patient_id=patient.id,
        department_id=req.department_id,
        doctor_id=req.doctor_id,
        booking_date=req.booking_date,
        expected_time_window=expected_window,
        token_number=patient.token_id,
        status="SCHEDULED"
    )
    db.add(app_obj)
    db.commit()
    db.refresh(app_obj)

    # 4. Generate/Verify Token
    token_obj = db.query(Token).filter(Token.token_number == patient.token_id, Token.token_date == date.today()).first()
    if not token_obj:
        token_obj = Token(
            appointment_id=app_obj.id,
            token_number=patient.token_id,
            token_date=date.today(),
            status="ISSUED"
        )
        db.add(token_obj)
        db.commit()
        db.refresh(token_obj)

    # 5. Insert into Queues
    q_entry = db.query(Queue).filter(Queue.patient_id == patient.id, Queue.status == "WAITING").first()
    if not q_entry:
        q_entry = Queue(
            department_id=req.department_id,
            patient_id=patient.id,
            token_id=token_obj.id,
            status="WAITING",
            estimated_wait_mins=15.0,
            priority_score=1.0
        )
        db.add(q_entry)
        db.commit()

    notification = Notification(
        patient_id=patient.id,
        type="APPOINTMENT_CONFIRMED",
        message=f"Appointment confirmed. Token {patient.token_id} is scheduled for {expected_window}.",
        status="SENT"
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    await notification_service.publish(patient, notification)

    # WebSocket Broadcast
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "message": f"Appointment booked for {patient.full_name} | Token {patient.token_id}",
        "token_id": patient.token_id
    })

    return AppointmentResponse(
        appointment_id=app_obj.id,
        patient_id=app_obj.patient_id,
        token_number=app_obj.token_number,
        expected_time_window=app_obj.expected_time_window,
        status=app_obj.status
    )

@router.get("/appointments/{id}", response_model=AppointmentResponse)
def get_appointment_endpoint(id: int, db: Session = Depends(get_db)):
    app_obj = db.query(Appointment).filter(Appointment.id == id).first()
    if not app_obj:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return AppointmentResponse(
        appointment_id=app_obj.id,
        patient_id=app_obj.patient_id,
        token_number=app_obj.token_number,
        expected_time_window=app_obj.expected_time_window,
        status=app_obj.status
    )

@router.get("/patients/{id}/queue")
def get_patient_queue_status(id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    serving_token = None
    ahead_count = 0
    est_wait = 15.0

    if p.current_department_id:
        serving_item = db.query(Queue).filter(
            Queue.department_id == p.current_department_id,
            Queue.status == "SERVING"
        ).first()
        if serving_item and serving_item.patient:
            serving_token = serving_item.patient.token_id

        patient_queue_id = db.query(Queue.id).filter(
            Queue.patient_id == p.id,
            Queue.department_id == p.current_department_id
        ).order_by(Queue.id.asc()).limit(1).scalar_subquery()
        ahead_count = db.query(Queue).filter(
            Queue.department_id == p.current_department_id,
            Queue.status == "WAITING",
            Queue.id < patient_queue_id
        ).count()

        dept = p.current_department
        if dept:
            est_wait = float(ahead_count * dept.avg_service_time_mins / max(dept.active_staff, 1))

    return {
        "Token": p.token_id,
        "Current serving token": serving_token,
        "Patients ahead": ahead_count,
        "Estimated wait": f"{int(est_wait)} minutes"
    }

