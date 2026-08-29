from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import datetime

from app.db.database import get_db
from app.db.models import Department, Patient, MedicalRecord, Billing, Prescription, Queue
from app.schemas.schemas import MedicalRecordResponse, DirectPharmacyPurchaseRequest, BillingResponse, BillingCreateRequest
from app.core.websockets import ws_manager

router = APIRouter()

class PaymentProcessRequest(BaseModel):
    patient_id: int
    amount: float
    payment_method: str = "CASH" # Allowed: CASH, UPI

class MedicineDispenseRequest(BaseModel):
    patient_id: int
    pharmacist_notes: Optional[str] = "All prescribed medicines dispensed with dosage guidelines."

@router.get("/billing/pending", response_model=List[MedicalRecordResponse])
def get_pending_billing(db: Session = Depends(get_db)):
    records = db.query(MedicalRecord).join(Patient).all()
    res = []
    for r in records:
        res.append(MedicalRecordResponse(
            id=r.id,
            patient_id=r.patient_id,
            patient_name=r.patient.full_name,
            patient_token=r.patient.token_id,
            doctor_notes=r.doctor_notes,
            diagnosis=r.diagnosis,
            lab_tests_ordered=r.lab_tests_ordered,
            prescription_json=r.prescription_json,
            total_bill_amount=r.total_bill_amount,
            is_paid=r.is_paid,
            payment_method=r.payment_method,
            is_dispensed=r.is_dispensed,
            pharmacist_notes=r.pharmacist_notes,
            created_at=r.created_at
        ))
    return res

@router.post("/billing/pay")
async def process_payment(req: PaymentProcessRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    mr = db.query(MedicalRecord).filter(MedicalRecord.patient_id == p.id).first()
    if not mr:
        mr = MedicalRecord(patient_id=p.id, total_bill_amount=req.amount)
        db.add(mr)

    method = req.payment_method.strip().upper()
    if method not in ["CASH", "UPI"]:
        raise HTTPException(status_code=400, detail="Payment method must be CASH or UPI")
    mr.is_paid = True
    mr.payment_method = method
    mr.total_bill_amount = req.amount

    if mr.prescription_json and mr.prescription_json != "[]":
        p.stage = "WAITING_PHARMACY"
        pharmacy_dept = db.query(Department).filter(Department.code == "PHARMACY").first()
        if pharmacy_dept:
            p.current_department_id = pharmacy_dept.id
    else:
        p.stage = "COMPLETED"

    # Also update billing table if a billing record exists
    b_record = db.query(Billing).filter(Billing.patient_id == p.id, Billing.payment_status == "UNPAID").first()
    if b_record:
        b_record.payment_status = "PAID"
        b_record.payment_method = req.payment_method
        b_record.payment_time = datetime.datetime.utcnow()

    db.commit()

    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"Payment of ₹{req.amount:.2f} completed for Token {p.token_id}",
        "token_id": p.token_id
    })

    return {
        "success": True,
        "message": f"Payment received for {p.full_name}. Moved to {p.stage}.",
        "stage": p.stage
    }

@router.post("/pharmacy/dispense")
async def dispense_medicines(req: MedicineDispenseRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    mr = db.query(MedicalRecord).filter(MedicalRecord.patient_id == p.id).first()
    if not mr:
        raise HTTPException(status_code=404, detail="Medical record not found")

    mr.is_dispensed = True
    mr.pharmacist_notes = req.pharmacist_notes
    p.stage = "COMPLETED"

    db.commit()

    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"Prescription dispensed for Token {p.token_id}. Patient checkout complete!",
        "token_id": p.token_id
    })

    return {
        "success": True,
        "message": f"Medicines dispensed for {p.full_name}. Journey completed."
    }

@router.post("/pharmacy/direct-purchase")
async def direct_pharmacy_purchase(req: DirectPharmacyPurchaseRequest, db: Session = Depends(get_db)):
    total = req.quantity * req.price_per_unit

    # assign a daily token number for OTC purchase
    today = datetime.date.today()
    last_token = db.query(Billing).order_by(Billing.id.desc()).first()
    # fallback simple incremental by billing id if Token model not used here
    next_num = (last_token.id + 1) if last_token else 1
    token_num = next_num

    pharmacy_dept = db.query(Department).filter(Department.code == "PHARMACY").first()

    pat = Patient(
        token_id=token_num,
        full_name=req.patient_name,
        age=30,
        gender="Other",
        phone="+1 (555) 000-0000",
        stage="COMPLETED",
        triage_priority=4,
        current_department_id=pharmacy_dept.id if pharmacy_dept else 1
    )
    db.add(pat)
    db.commit()
    db.refresh(pat)

    method = req.payment_method.strip().upper()
    if method not in ["CASH", "UPI"]:
        raise HTTPException(status_code=400, detail="Payment method must be CASH or UPI")

    mr = MedicalRecord(
        patient_id=pat.id,
        doctor_notes="Direct OTC Purchase at Counter",
        prescription_json=f'[{{"name": "{req.medicine_name}", "dosage": "OTC Purchase", "qty": {req.quantity}}}]',
        total_bill_amount=total,
        is_paid=True,
        payment_method=method,
        is_dispensed=True,
        pharmacist_notes=f"Dispensed OTC {req.medicine_name} x{req.quantity}"
    )
    db.add(mr)

    # Insert into billing table
    b_record = Billing(
        patient_id=pat.id,
        total_amount=total,
        payment_status="PAID",
        payment_method=method,
        payment_time=datetime.datetime.utcnow()
    )
    db.add(b_record)
    db.commit()

    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"Direct OTC Purchase ₹{total:.2f} completed for {req.patient_name} (Token {token_num})",
        "token_id": token_num
    })

    return {
        "success": True,
        "token_id": token_num,
        "total_amount": total,
        "message": f"Direct purchase of {req.medicine_name} x{req.quantity} completed!"
    }

# --------------------------------------------------
# NEW BILLING APIS REQUESTED BY USER
# --------------------------------------------------

@router.post("/billing", response_model=BillingResponse)
def create_billing_record(req: BillingCreateRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    bill = Billing(
        patient_id=req.patient_id,
        appointment_id=req.appointment_id,
        prescription_id=req.prescription_id,
        total_amount=req.total_amount,
        payment_status="UNPAID"
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)

    return BillingResponse(
        id=bill.id,
        patient_id=bill.patient_id,
        appointment_id=bill.appointment_id,
        prescription_id=bill.prescription_id,
        total_amount=bill.total_amount,
        payment_status=bill.payment_status,
        payment_method=bill.payment_method,
        payment_time=bill.payment_time
    )

@router.post("/billing/{id}/payment", response_model=BillingResponse)
async def make_billing_payment(id: int, payment_method: str = "CASH", db: Session = Depends(get_db)):
    bill = db.query(Billing).filter(Billing.id == id).first()
    if not bill:
        raise HTTPException(status_code=404, detail="Billing record not found")

    method = payment_method.strip().upper()
    if method not in ["CASH", "UPI"]:
        raise HTTPException(status_code=400, detail="Payment method must be CASH or UPI")

    bill.payment_status = "PAID"
    bill.payment_method = method
    bill.payment_time = datetime.datetime.utcnow()

    # Move patient to WAITING_PHARMACY if prescription is active, otherwise COMPLETED
    p = bill.patient
    if p:
        if bill.prescription_id:
            p.stage = "WAITING_PHARMACY"
            pharm_dept = db.query(Department).filter(Department.code == "PHARMACY").first()
            if pharm_dept:
                p.current_department_id = pharm_dept.id
                
                # Update queue entry
                q_rec = db.query(Queue).filter(Queue.patient_id == p.id, Queue.status == "WAITING").first()
                if q_rec:
                    q_rec.department_id = pharm_dept.id
        else:
            p.stage = "COMPLETED"

        # Sync MedicalRecord table too
        mr = db.query(MedicalRecord).filter(MedicalRecord.patient_id == p.id).first()
        if mr:
            mr.is_paid = True
            mr.payment_method = payment_method

    db.commit()
    db.refresh(bill)

    # Broadcast event
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "message": f"Payment received for Token {p.token_id if p else 'Patient'}. Status: PAID.",
        "token_id": p.token_id if p else None
    })

    return BillingResponse(
        id=bill.id,
        patient_id=bill.patient_id,
        appointment_id=bill.appointment_id,
        prescription_id=bill.prescription_id,
        total_amount=bill.total_amount,
        payment_status=bill.payment_status,
        payment_method=bill.payment_method,
        payment_time=bill.payment_time
    )

@router.post("/billing/{id}/collect", response_model=BillingResponse)
async def collect_medicines_endpoint(id: int, db: Session = Depends(get_db)):
    bill = db.query(Billing).filter(Billing.id == id).first()
    if not bill:
        raise HTTPException(status_code=404, detail="Billing record not found")

    p = bill.patient
    if p:
        p.stage = "COMPLETED"
        
        # Complete all queues
        q_recs = db.query(Queue).filter(Queue.patient_id == p.id).all()
        for q in q_recs:
            q.status = "COMPLETED"
            q.completed_time = datetime.datetime.utcnow()

        # Sync MedicalRecord
        mr = db.query(MedicalRecord).filter(MedicalRecord.patient_id == p.id).first()
        if mr:
            mr.is_dispensed = True

    db.commit()
    db.refresh(bill)

    # Broadcast Event
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "message": f"Medicines collected for Token {p.token_id if p else 'Patient'}. Journey complete.",
        "token_id": p.token_id if p else None
    })

    return BillingResponse(
        id=bill.id,
        patient_id=bill.patient_id,
        appointment_id=bill.appointment_id,
        prescription_id=bill.prescription_id,
        total_amount=bill.total_amount,
        payment_status=bill.payment_status,
        payment_method=bill.payment_method,
        payment_time=bill.payment_time
    )
