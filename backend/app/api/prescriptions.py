from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import datetime

from app.db.database import get_db
from app.db.models import Prescription, PrescriptionItem, Medicine, Patient, Doctor, Billing, Department, Queue
from app.schemas.schemas import PrescriptionCreateRequest, PrescriptionResponse, PrescriptionItemResponse
from app.core.websockets import ws_manager

router = APIRouter()

@router.post("/prescriptions", response_model=PrescriptionResponse)
async def create_prescription(req: PrescriptionCreateRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    doc = db.query(Doctor).filter(Doctor.id == req.doctor_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor not found")

    # Create prescription
    pres = Prescription(
        patient_id=req.patient_id,
        doctor_id=req.doctor_id,
        diagnosis=req.diagnosis or "General checkup",
        status="PENDING"
    )
    db.add(pres)
    db.commit()
    db.refresh(pres)

    # Add items
    items_response = []
    for item in req.items:
        med = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if not med:
            raise HTTPException(status_code=404, detail=f"Medicine ID {item.medicine_id} not found")
        
        pi = PrescriptionItem(
            prescription_id=pres.id,
            medicine_id=med.id,
            quantity=item.quantity
        )
        db.add(pi)
        db.flush()
        
        # Deduct stock
        med.stock = max(med.stock - item.quantity, 0)

        items_response.append(PrescriptionItemResponse(
            id=pi.id,
            medicine_id=med.id,
            medicine_name=med.name,
            quantity=item.quantity,
            price=med.price
        ))

    db.commit()
    db.refresh(pres)

    return PrescriptionResponse(
        id=pres.id,
        patient_id=pres.patient_id,
        doctor_id=pres.doctor_id,
        diagnosis=pres.diagnosis,
        status=pres.status,
        created_at=pres.created_at,
        items=items_response
    )

@router.get("/prescriptions/{patient_id}", response_model=List[PrescriptionResponse])
def get_patient_prescriptions(patient_id: int, db: Session = Depends(get_db)):
    prescriptions = db.query(Prescription).filter(Prescription.patient_id == patient_id).all()
    res = []
    for p in prescriptions:
        items = []
        for item in p.prescription_items:
            med = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
            items.append(PrescriptionItemResponse(
                id=item.id,
                medicine_id=item.medicine_id,
                medicine_name=med.name if med else "Unknown",
                quantity=item.quantity,
                price=med.price if med else 10.0
            ))
        res.append(PrescriptionResponse(
            id=p.id,
            patient_id=p.patient_id,
            doctor_id=p.doctor_id,
            diagnosis=p.diagnosis,
            status=p.status,
            created_at=p.created_at,
            items=items
        ))
    return res

@router.post("/prescriptions/{id}/send-to-pharmacy")
async def send_to_pharmacy_endpoint(id: int, db: Session = Depends(get_db)):
    pres = db.query(Prescription).filter(Prescription.id == id).first()
    if not pres:
        raise HTTPException(status_code=404, detail="Prescription not found")

    pres.status = "SENT_TO_PHARMACY"

    # Calculate medicines total cost
    med_cost = 0.0
    for item in pres.prescription_items:
        med = db.query(Medicine).filter(Medicine.id == item.medicine_id).first()
        if med:
            med_cost += med.price * item.quantity

    # Total bill = Consultation ($65.0) + Test ($50.0) + Medicine Cost
    total_amount = 65.0 + 50.0 + med_cost

    # Automatically generate bill
    billing_item = db.query(Billing).filter(Billing.prescription_id == pres.id).first()
    if not billing_item:
        billing_item = Billing(
            patient_id=pres.patient_id,
            prescription_id=pres.id,
            total_amount=total_amount,
            payment_status="UNPAID"
        )
        db.add(billing_item)
        db.commit()

    # Move patient to WAITING_BILLING stage
    p = db.query(Patient).filter(Patient.id == pres.patient_id).first()
    if p:
        p.stage = "WAITING_BILLING"
        billing_dept = db.query(Department).filter(Department.code == "BILLING").first()
        if billing_dept:
            p.current_department_id = billing_dept.id
            
            # Put into Billing Queue
            q_rec = db.query(Queue).filter(Queue.patient_id == p.id, Queue.status == "WAITING").first()
            if q_rec:
                q_rec.department_id = billing_dept.id
            else:
                q_rec = Queue(
                    department_id=billing_dept.id,
                    patient_id=p.id,
                    status="WAITING"
                )
                db.add(q_rec)

    db.commit()

    # Broadcast WebSocket event
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "message": f"Prescription {pres.id} sent to Pharmacy. Invoice generated for {p.full_name if p else 'Patient'}.",
        "token_id": p.token_id if p else None
    })

    return {
        "success": True,
        "message": "Prescription sent to billing/pharmacy. Total invoice generated.",
        "bill_id": billing_item.id,
        "total_amount": total_amount
    }
