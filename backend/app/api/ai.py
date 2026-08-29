import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.websockets import ws_manager
from app.db.database import get_db
from app.db.models import (
    Department,
    LabRecommendation,
    Notification,
    Patient,
    Queue,
    QueueItem,
    ResourceAllocation,
    Token,
)

import sys
import os

ml_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "ml")
if ml_path not in sys.path:
    sys.path.insert(0, ml_path)

from predictor import flow_predictor

router = APIRouter()


class WaitPredictionRequest(BaseModel):
    department_id: int
    queue_length: Optional[int] = Field(default=None, ge=0)
    average_service_time: Optional[float] = Field(default=None, gt=0)
    active_doctors: Optional[int] = Field(default=None, ge=1)
    patients_in_service: Optional[int] = Field(default=None, ge=0)
    time_of_day: Optional[int] = Field(default=None, ge=0, le=23)
    day_of_week: Optional[int] = Field(default=None, ge=0, le=6)
    emergency_load: Optional[int] = Field(default=None, ge=0)
    recent_arrival_rate: Optional[float] = Field(default=None, ge=0)


class BottleneckPredictionRequest(WaitPredictionRequest):
    prediction_horizon: int = Field(default=30, ge=5, le=180)


class RecommendationRequest(BottleneckPredictionRequest):
    patient_id: Optional[int] = None
    lab_test_id: Optional[int] = None
    available_lab_ids: List[int] = Field(default_factory=list)


class SimulateArrivalsRequest(BaseModel):
    department_id: int
    count: int = Field(default=5, ge=1, le=50)


def _department_features(req: WaitPredictionRequest, department: Department, db: Session) -> dict:
    queue_length = req.queue_length
    if queue_length is None:
        queue_length = db.query(Queue).filter(
            Queue.department_id == department.id,
            Queue.status.in_(["WAITING", "SERVING"])
        ).count()
    active_doctors = req.active_doctors or max(department.active_staff, 1)
    in_service = req.patients_in_service
    if in_service is None:
        in_service = db.query(Queue).filter(
            Queue.department_id == department.id,
            Queue.status == "SERVING"
        ).count()
    emergency_load = req.emergency_load
    if emergency_load is None:
        emergency_load = db.query(Patient).filter(
            Patient.current_department_id == department.id,
            Patient.emergency_flag == True,
            Patient.stage != "COMPLETED"
        ).count()
    recent_arrival_rate = req.recent_arrival_rate
    if recent_arrival_rate is None:
        since = datetime.datetime.utcnow() - datetime.timedelta(minutes=30)
        recent_arrival_rate = db.query(Queue).filter(
            Queue.department_id == department.id,
            Queue.entry_time >= since
        ).count() / 0.5
    return {
        "queue_length": queue_length,
        "average_service_time": req.average_service_time or department.avg_service_time_mins,
        "active_doctors": active_doctors,
        "patients_in_service": in_service,
        "emergency_load": emergency_load,
        "recent_arrival_rate": round(recent_arrival_rate, 2),
        "time_of_day": req.time_of_day,
        "day_of_week": req.day_of_week,
    }


def _predict_wait(department: Department, features: dict) -> dict:
    return flow_predictor.predict_wait_details(
        dept_code=department.code,
        queue_len=features["queue_length"],
        active_staff=features["active_doctors"],
        triage_priority=4,
        avg_service_time=features["average_service_time"],
        patients_in_service=features["patients_in_service"],
        emergency_load=features["emergency_load"],
        recent_arrival_rate=features["recent_arrival_rate"],
        time_of_day=features["time_of_day"],
        day_of_week=features["day_of_week"],
    )


@router.post("/ai/predict-wait")
def predict_wait(req: WaitPredictionRequest, db: Session = Depends(get_db)):
    department = db.query(Department).filter(Department.id == req.department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    features = _department_features(req, department, db)
    prediction = _predict_wait(department, features)
    return {
        "department": department.name,
        "department_id": department.id,
        **features,
        **prediction,
    }


@router.post("/ai/predict-bottleneck")
def predict_bottleneck(req: BottleneckPredictionRequest, db: Session = Depends(get_db)):
    department = db.query(Department).filter(Department.id == req.department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    features = _department_features(req, department, db)
    wait = _predict_wait(department, features)
    risk = flow_predictor.predict_bottleneck_risk(
        department.code, features["queue_length"], features["active_doctors"], features["average_service_time"]
    )
    service_capacity = max(1, features["active_doctors"] * req.prediction_horizon / features["average_service_time"])
    predicted_queue = max(0, round(features["queue_length"] + features["recent_arrival_rate"] * req.prediction_horizon / 60 - service_capacity + features["emergency_load"] * 0.5))
    risk_level = "CRITICAL" if predicted_queue >= department.total_capacity or risk["risk_level"] == "CRITICAL" else ("HIGH" if predicted_queue >= department.total_capacity * 0.7 or risk["is_bottleneck"] else "MEDIUM" if predicted_queue >= department.total_capacity * 0.4 else "LOW")
    return {
        "department": department.name,
        "department_id": department.id,
        "current_queue": features["queue_length"],
        "predicted_queue": predicted_queue,
        "prediction_horizon": req.prediction_horizon,
        "risk": risk_level,
        "model_probability": risk["bottleneck_probability"],
        "predicted_wait_minutes": wait["predicted_wait_minutes"],
    }


@router.post("/ai/recommend")
async def recommend(req: RecommendationRequest, db: Session = Depends(get_db)):
    department = db.query(Department).filter(Department.id == req.department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    features = _department_features(req, department, db)
    wait = _predict_wait(department, features)
    bottleneck = predict_bottleneck(req, db)
    recommendations = []

    # Lab-based recommendations removed in minimal prototype (Lab module disabled)

    if bottleneck["risk"] in ["HIGH", "CRITICAL"]:
        resource = db.query(ResourceAllocation).filter(
            ResourceAllocation.department_id == department.id,
            ResourceAllocation.status == "AVAILABLE",
            ResourceAllocation.quantity > 0,
        ).first()
        if resource:
            recommendations.append({
                "action": "ALLOCATE_RESOURCE",
                "recommendation": f"Allocate {resource.resource_name} to {department.name}.",
                "reason": f"The department is predicted to reach {bottleneck['predicted_queue']} queued patients within {req.prediction_horizon} minutes.",
                "resource": resource.resource_name,
            })

    if features["emergency_load"] > 0:
        recommendations.append({
            "action": "ADJUST_EMERGENCY_PRIORITY",
            "recommendation": "Keep emergency patients at priority 1 and preserve the existing queue.",
            "reason": f"There are {features['emergency_load']} active emergency cases; priority adjustment reduces clinical risk without cancelling queued patients.",
        })

    if wait["risk"] in ["MEDIUM", "HIGH"]:
        recommendations.append({
            "action": "NOTIFY_DELAY",
            "recommendation": "Notify waiting patients about the expected delay.",
            "reason": f"The model predicts {wait['predicted_wait_minutes']:.1f} minutes with {wait['risk']} risk for {department.name}.",
        })

    return {
        "department": department.name,
        "prediction": {**wait, "bottleneck": bottleneck},
        "recommendations": recommendations,
    }


@router.post("/ai/simulate-arrivals")
async def simulate_arrivals(req: SimulateArrivalsRequest, db: Session = Depends(get_db)):
    department = db.query(Department).filter(Department.id == req.department_id).first()
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    # Create numeric simulated tokens aligned with daily token model
    last_token = db.query(Token.token_number).order_by(Token.token_number.desc()).first()
    start_num = (last_token[0] + 1) if last_token else 1
    created = []
    for offset in range(req.count):
        token_number = start_num + offset
        patient = Patient(
            token_id=token_number,
            full_name=f"Demo Arrival {offset + 1}",
            age=30 + offset,
            gender="Other",
            phone=f"+1-555-02{offset:02d}",
            stage="WAITING_DOCTOR" if department.dept_type == "OPD" else "WAITING_BILLING",
            triage_priority=4,
            current_department_id=department.id,
            emergency_flag=False,
        )
        db.add(patient)
        db.flush()
        token = Token(token_number=token_number, status="ISSUED")
        db.add(token)
        db.flush()
        db.add(Queue(department_id=department.id, patient_id=patient.id, token_id=token.id, status="WAITING", priority_score=1.0))
        db.add(QueueItem(patient_id=patient.id, department_id=department.id, stage=patient.stage, status="WAITING", priority_score=1.0))
        created.append(token_number)
    db.commit()
    features = _department_features(WaitPredictionRequest(department_id=department.id), department, db)
    wait = _predict_wait(department, features)
    await ws_manager.broadcast({"type": "QUEUE_UPDATED", "department_id": department.id, "simulated_arrivals": req.count})
    await ws_manager.broadcast({"type": "WAITING_TIME_UPDATED", "department_id": department.id, "predicted_wait_minutes": wait["predicted_wait_minutes"]})
    return {"success": True, "department": department.name, "created": created, "count": req.count, "prediction": wait}
