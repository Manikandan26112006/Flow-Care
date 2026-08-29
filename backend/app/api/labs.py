import sys
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

# Ensure ML predictor is importable
ml_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ml")
if ml_path not in sys.path:
    sys.path.insert(0, ml_path)

from predictor import flow_predictor
from app.db.database import get_db
from app.db.models import Department, Patient, Queue, Lab, LabTest, LabRecommendation
from app.schemas.schemas import LabResponse, LabAllocateRequest

router = APIRouter()

@router.get("/labs", response_model=List[LabResponse])
def get_labs_endpoint(db: Session = Depends(get_db)):
    labs = db.query(Lab).all()
    res = []
    for l in labs:
        # Fetch department queue count
        q_len = db.query(Queue).filter(Queue.department_id == l.department_id, Queue.status == "WAITING").count()
        
        # Estimate waiting time using ML or fallback
        dept = l.department
        est_wait = float(q_len * dept.avg_service_time_mins / max(l.active_staff, 1)) if dept else 15.0

        res.append(LabResponse(
            id=l.id,
            lab_name=l.name,
            current_queue=q_len,
            estimated_waiting_time=est_wait,
            capacity=l.capacity
        ))
    return res

@router.post("/lab/allocate")
def allocate_lab_endpoint(req: LabAllocateRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    test = db.query(LabTest).filter(LabTest.id == req.lab_test_id).first()
    if not test:
        raise HTTPException(status_code=404, detail="Lab test not found")

    # Fetch available labs from request list
    available_labs = db.query(Lab).filter(Lab.id.in_(req.available_lab_ids)).all()
    if not available_labs:
        raise HTTPException(status_code=400, detail="No valid available labs provided")

    best_lab = None
    min_predicted_wait = float('inf')

    # Predict wait time for each lab to choose the lowest wait time
    for lab in available_labs:
        q_len = db.query(Queue).filter(
            Queue.department_id == lab.department_id, 
            Queue.status == "WAITING"
        ).count()
        
        dept = lab.department
        # Calculate predicted wait time
        est_wait = float((q_len + 1) * (dept.avg_service_time_mins if dept else 15.0) / max(lab.active_staff, 1))

        if q_len >= lab.capacity:
            continue

        if est_wait < min_predicted_wait:
            min_predicted_wait = est_wait
            best_lab = lab

    if not best_lab:
        raise HTTPException(status_code=409, detail="All available labs are at capacity")

    # Create recommendation record
    rec = LabRecommendation(
        patient_id=p.id,
        source_lab_id=p.assigned_lab_id or best_lab.department_id, # Source represents current assigned lab
        target_lab_id=best_lab.department_id,
        reason=f"Recommended {best_lab.name} based on lower wait time of {int(min_predicted_wait)} mins",
        wait_savings_mins=15.0,
        status="PENDING"
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    return {
        "success": True,
        "recommended_lab_id": best_lab.id,
        "recommended_lab_name": best_lab.name,
        "predicted_waiting_time": min_predicted_wait,
        "reason": rec.reason
    }
