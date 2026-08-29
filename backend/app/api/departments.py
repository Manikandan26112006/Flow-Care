import sys
import os
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

# Ensure ML predictor is importable
ml_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ml")
if ml_path not in sys.path:
    sys.path.insert(0, ml_path)

from predictor import flow_predictor
from app.db.database import get_db
from app.db.models import Department, Doctor, QueueItem
from app.schemas.schemas import DepartmentResponse, DoctorResponse

router = APIRouter()

@router.get("/departments", response_model=List[DepartmentResponse])
def get_departments(db: Session = Depends(get_db)):
    departments = db.query(Department).all()
    result = []

    for d in departments:
        # Count active waiting queue items
        active_q_count = db.query(QueueItem).filter(
            QueueItem.department_id == d.id,
            QueueItem.status.in_(["WAITING", "IN_SERVICE"])
        ).count()

        # ML estimate for department wait time
        est_wait = flow_predictor.predict_wait_time(
            dept_code=d.code,
            queue_len=active_q_count,
            active_staff=d.active_staff,
            avg_service_time=d.avg_service_time_mins
        )

        bottleneck_info = flow_predictor.predict_bottleneck_risk(
            dept_code=d.code,
            queue_len=active_q_count,
            active_staff=d.active_staff,
            avg_service_time=d.avg_service_time_mins
        )

        result.append(DepartmentResponse(
            id=d.id,
            name=d.name,
            code=d.code,
            dept_type=d.dept_type,
            location=d.location,
            total_capacity=d.total_capacity,
            active_staff=d.active_staff,
            avg_service_time_mins=d.avg_service_time_mins,
            current_queue_count=active_q_count,
            estimated_dept_wait_mins=est_wait,
            congestion_level=bottleneck_info["risk_level"],
            is_active=d.is_active
        ))

    return result

@router.get("/doctors", response_model=List[DoctorResponse])
def get_doctors(db: Session = Depends(get_db)):
    doctors = db.query(Doctor).all()
    return doctors
