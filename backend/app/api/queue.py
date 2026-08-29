from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import datetime

from app.db.database import get_db
from app.db.models import Department, Patient, QueueItem, LabRecommendation, Queue, Token, Notification
from app.schemas.schemas import QueueItemResponse, LabRerouteRequest, RecommendationResponse, QueueResponse
from app.core.websockets import ws_manager
from app.services.notifications import notification_service

def _queue_snapshot(department: Department, db: Session) -> dict:
    waiting = db.query(Queue).filter(
        Queue.department_id == department.id,
        Queue.status == "WAITING"
    ).all()
    serving = db.query(Queue).filter(
        Queue.department_id == department.id,
        Queue.status == "SERVING"
    ).first()
    queue_length = len(waiting)
    estimated_wait = queue_length * department.avg_service_time_mins / max(department.active_staff, 1)
    return {
        "department_id": department.id,
        "queue_length": queue_length,
        "current_token": serving.patient.token_id if serving and serving.patient else None,
        "estimated_waiting_time": round(estimated_wait, 1),
        "capacity": department.total_capacity,
        "utilization": round(queue_length / max(department.total_capacity, 1) * 100, 1),
    }

router = APIRouter()

# Keep backward-compatible route for frontend list view
@router.get("/queue", response_model=List[QueueItemResponse])
def get_queue(dept_id: Optional[int] = None, stage: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(QueueItem).join(Patient).join(Department)
    if dept_id:
        query = query.filter(QueueItem.department_id == dept_id)
    if stage:
        query = query.filter(QueueItem.stage == stage)

    items = query.order_by(Patient.triage_priority.asc(), QueueItem.id.asc()).all()

    res = []
    for idx, item in enumerate(items, 1):
        res.append(QueueItemResponse(
            id=item.id,
            patient_id=item.patient_id,
            patient_name=item.patient.full_name,
            patient_token=item.patient.token_id,
            department_id=item.department_id,
            department_name=item.department.name,
            stage=item.stage,
            position=idx,
            status=item.status,
            estimated_wait_mins=item.estimated_wait_mins,
            priority_score=item.priority_score,
            entry_time=item.entry_time
        ))
    return res

@router.post("/queue/reroute")
async def reroute_patient_lab(req: LabRerouteRequest, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    target_lab = db.query(Department).filter(Department.id == req.target_lab_id).first()
    if not target_lab or target_lab.dept_type != "LAB":
        raise HTTPException(status_code=400, detail="Target department is not a valid Lab")

    old_lab_name = p.assigned_lab.name if p.assigned_lab else "Current Lab"

    # Update patient lab assignment & current department
    p.assigned_lab_id = target_lab.id
    p.current_department_id = target_lab.id
    p.stage = "WAITING_LAB"

    # Sync Queue and QueueItem records
    for model in [Queue, QueueItem]:
        q_rec = db.query(model).filter(model.patient_id == p.id, model.status == "WAITING").first()
        if q_rec:
            q_rec.department_id = target_lab.id

    # Mark existing pending lab recommendations for this patient as ACCEPTED
    recs = db.query(LabRecommendation).filter(
        LabRecommendation.patient_id == p.id,
        LabRecommendation.status == "PENDING"
    ).all()
    for r in recs:
        r.status = "ACCEPTED"

    db.commit()

    # Broadcast WebSocket event
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATE",
        "message": f"AI Action: Patient {p.token_id} rerouted to {target_lab.name} ({req.reason})",
        "token_id": p.token_id,
        "new_lab": target_lab.name
    })

    return {
        "success": True,
        "message": f"Successfully rerouted {p.full_name} ({p.token_id}) from {old_lab_name} to {target_lab.name}",
        "new_lab_name": target_lab.name
    }

# --------------------------------------------------
# NEW PLURAL QUEUE APIS REQUESTED BY USER
# --------------------------------------------------

@router.get("/queues")
def get_all_queues(db: Session = Depends(get_db)):
    depts = db.query(Department).filter(Department.is_active == True).all()
    result = {}
    for d in depts:
        q_len = db.query(Queue).filter(Queue.department_id == d.id, Queue.status == "WAITING").count()
        curr_serv = db.query(Queue).filter(Queue.department_id == d.id, Queue.status == "SERVING").first()
        current_token = curr_serv.patient.token_id if (curr_serv and curr_serv.patient) else None
        
        utilization = float(q_len) / float(d.total_capacity) * 100.0 if d.total_capacity > 0 else 0.0
        est_wait = float(q_len * d.avg_service_time_mins / max(d.active_staff, 1))

        result[d.name] = {
            "department_id": d.id,
            "queue_length": q_len,
            "current_token": current_token,
            "average_service_time": d.avg_service_time_mins,
            "estimated_waiting_time": est_wait,
            "capacity": d.total_capacity,
            "utilization": round(utilization, 1)
        }
    return result

@router.get("/queues/{department_id}", response_model=QueueResponse)
def get_department_queue_detail(department_id: int, db: Session = Depends(get_db)):
    d = db.query(Department).filter(Department.id == department_id).first()
    if not d:
        raise HTTPException(status_code=404, detail="Department not found")

    snapshot = _queue_snapshot(d, db)
    return QueueResponse(
        queue_length=snapshot["queue_length"],
        current_token=snapshot["current_token"],
        average_service_time=d.avg_service_time_mins,
        estimated_waiting_time=snapshot["estimated_waiting_time"],
        capacity=snapshot["capacity"],
        utilization=snapshot["utilization"]
    )

@router.post("/queues/call-next")
async def call_next_patient(department_id: int, db: Session = Depends(get_db)):
    # Find next patient in WAITING status, ordered by triage priority and then entry order
    next_q = db.query(Queue).filter(
        Queue.department_id == department_id,
        Queue.status == "WAITING"
    ).order_by(Queue.priority_score.desc(), Queue.entry_time.asc()).first()

    if not next_q or not next_q.patient:
        raise HTTPException(status_code=404, detail="No waiting patients in this department")

    # Set serving statuses
    next_q.status = "SERVING"
    next_q.called_time = datetime.datetime.utcnow()

    # Sync QueueItem record
    qi = db.query(QueueItem).filter(
        QueueItem.patient_id == next_q.patient_id,
        QueueItem.department_id == department_id
    ).first()
    if qi:
        qi.status = "IN_SERVICE"
        qi.called_time = datetime.datetime.utcnow()

    # Update patient stage
    p = next_q.patient
    dept = db.query(Department).filter(Department.id == department_id).first()
    if dept and dept.dept_type == "LAB":
        p.stage = "IN_LAB"
    else:
        p.stage = "IN_DOCTOR_CONSULT"

    # Also make sure the Token table record is updated to ACTIVE
    tok = db.query(Token).filter(Token.token_number == p.token_id).first()
    if tok:
        tok.status = "ACTIVE"

    db.commit()

    called_notification = Notification(
        patient_id=p.id,
        type="TOKEN_CALLED",
        message=f"Token {p.token_id} is now being called. Please proceed to {dept.name if dept else 'the consultation area'}."
    )
    approaching_notifications = []
    for waiting_queue in db.query(Queue).filter(
        Queue.department_id == department_id,
        Queue.status == "WAITING"
    ).order_by(Queue.priority_score.desc(), Queue.entry_time.asc()).limit(2).all():
        approaching_notifications.append(Notification(
            patient_id=waiting_queue.patient_id,
            type="QUEUE_APPROACHING",
            message="Your turn is approaching. Please proceed to the consultation area."
        ))
    db.add_all([called_notification, *approaching_notifications])
    db.commit()
    db.refresh(called_notification)
    for notification in approaching_notifications:
        db.refresh(notification)
    await notification_service.publish(p, called_notification)
    for notification in approaching_notifications:
        if notification.patient:
            await notification_service.publish(notification.patient, notification)

    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "data": _queue_snapshot(dept, db) if dept else None
    })
    await ws_manager.broadcast({
        "type": "WAITING_TIME_UPDATED",
        "department_id": department_id,
        "estimated_waiting_time": _queue_snapshot(dept, db)["estimated_waiting_time"] if dept else 0
    })

    # Broadcast WebSocket Token Call event
    await ws_manager.broadcast({
        "type": "TOKEN_CALLED",
        "message": f"Token {p.token_id} is called to {dept.name if dept else 'Consultation'}",
        "token_id": p.token_id,
        "department_name": dept.name if dept else "OPD"
    })

    return {
        "success": True,
        "called_patient": p.full_name,
        "token": p.token_id,
        "stage": p.stage
    }

@router.post("/queues/{token}/arrive")
async def mark_patient_arrived(token: str, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.token_id.ilike(token.strip())).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    p.stage = "ARRIVED"
    
    # Sync Queue records
    q_recs = db.query(Queue).filter(Queue.patient_id == p.id, Queue.status == "WAITING").all()
    for q in q_recs:
        q.estimated_wait_mins = 10.0 # reset estimated wait

    db.commit()

    # Broadcast WebSocket Event
    await ws_manager.broadcast({
        "type": "PATIENT_ARRIVED",
        "message": f"Patient {p.full_name} ({p.token_id}) checked in / arrived.",
        "token_id": p.token_id
    })

    return {"success": True, "message": f"Patient {p.full_name} marked as ARRIVED"}

@router.post("/queues/{token}/start")
async def mark_consultation_started(token: str, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.token_id.ilike(token.strip())).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    dept = p.current_department
    if dept and dept.dept_type == "LAB":
        p.stage = "IN_LAB"
    else:
        p.stage = "IN_DOCTOR_CONSULT"

    # Sync active queues
    for model in [Queue, QueueItem]:
        q = db.query(model).filter(model.patient_id == p.id, model.status == "WAITING").first()
        if q:
            q.status = "SERVING" if model == Queue else "IN_SERVICE"
            q.called_time = datetime.datetime.utcnow()

    db.commit()

    # Broadcast WebSocket Event
    await ws_manager.broadcast({
        "type": "PATIENT_ARRIVED",
        "message": f"Consultation started for token {p.token_id}",
        "token_id": p.token_id
    })

    return {"success": True, "message": f"Consultation started for {p.full_name}"}

@router.post("/queues/{token}/complete")
async def mark_consultation_completed(token: str, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.token_id.ilike(token.strip())).first()
    if not p:
        raise HTTPException(status_code=404, detail="Patient not found")

    p.stage = "CONSULT_COMPLETED"

    # Complete active queues in both tables
    for model in [Queue, QueueItem]:
        q_recs = db.query(model).filter(
            model.patient_id == p.id,
            model.status.in_(["WAITING", "SERVING", "IN_SERVICE"])
        ).all()
        for q in q_recs:
            q.status = "COMPLETED"
            if model == Queue:
                q.completed_time = datetime.datetime.utcnow()
            else:
                q.complete_time = datetime.datetime.utcnow()

    # Mark token complete if checking out
    tok = db.query(Token).filter(Token.token_number == p.token_id).first()
    if tok:
        tok.status = "COMPLETED"

    db.commit()

    # Broadcast WebSocket Event
    await ws_manager.broadcast({
        "type": "QUEUE_UPDATED",
        "message": f"Consultation completed for token {p.token_id}",
        "token_id": p.token_id
    })

    return {"success": True, "message": f"Consultation completed for {p.full_name}"}
