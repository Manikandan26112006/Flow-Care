from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime

class DepartmentResponse(BaseModel):
    id: int
    name: str
    code: str
    dept_type: str
    location: str
    total_capacity: int
    active_staff: int
    avg_service_time_mins: float
    current_queue_count: int = 0
    estimated_dept_wait_mins: float = 0.0
    congestion_level: str = "LOW" # LOW, MODERATE, HIGH, CRITICAL
    utilization_pct: float = 0.0
    is_active: bool

    class Config:
        from_attributes = True

class AppointmentResponse(BaseModel):
    appointment_id: int
    patient_id: Optional[int] = None
    token_number: int
    expected_time_window: str
    status: str

    class Config:
        from_attributes = True

class AppointmentCreateRequest(BaseModel):
    patient_id: Optional[int] = None
    full_name: Optional[str] = None
    age: Optional[int] = None
    gender: Optional[str] = "Other"
    phone: Optional[str] = None
    email: Optional[str] = None
    department_id: int
    doctor_id: Optional[int] = None
    booking_date: str = "2026-08-29"
    # preferred_time removed for kiosk simplification


class DoctorResponse(BaseModel):
    id: int
    name: str
    specialization: str
    room_number: str
    department_id: int
    status: str
    avg_consult_time_mins: float

    class Config:
        from_attributes = True

class PatientBookRequest(BaseModel):
    full_name: str
    age: int
    gender: str = "Other"
    phone: str
    department_id: int
    doctor_id: Optional[int] = None
    booking_date: Optional[str] = "2026-08-29"
    triage_priority: int = 4 # 1-Emergency, 2-High, 3-Medium, 4-Low

class PatientResponse(BaseModel):
    id: int
    token_id: int
    full_name: str
    age: int
    gender: str
    phone: str
    stage: str
    triage_priority: int
    booking_date: Optional[str] = None
    expected_time_window: Optional[str] = None
    current_department_id: Optional[int] = None
    current_department_name: Optional[str] = None
    assigned_doctor_id: Optional[int] = None
    assigned_doctor_name: Optional[str] = None
    # QR and lab fields removed for kiosk simplification
    emergency_flag: bool
    queue_position: Optional[int] = None
    currently_serving_token: Optional[int] = None
    patients_ahead: int = 0
    estimated_wait_mins: float = 0.0
    status_message: str = "Appointment confirmed"
    simulated_whatsapp: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class PatientStageUpdate(BaseModel):
    patient_id: int
    next_stage: str # ARRIVED, WAITING_DOCTOR, IN_DOCTOR_CONSULT, CONSULT_COMPLETED, WAITING_LAB, IN_LAB, WAITING_BILLING, WAITING_PHARMACY, COMPLETED
    assigned_doctor_id: Optional[int] = None
    # assigned_lab removed
    diagnosis: Optional[str] = None
    lab_tests_ordered: Optional[str] = None
    prescription_json: Optional[str] = None
    bill_amount: Optional[float] = None

class DirectPharmacyPurchaseRequest(BaseModel):
    patient_name: str
    medicine_name: str
    quantity: int
    price_per_unit: float
    payment_method: str = "CASH"

class PatientTriageUpdate(BaseModel):
    patient_id: int
    triage_priority: int # 1, 2, 3, 4
    # triage_reason removed

class LabRerouteRequest(BaseModel):
    patient_id: int
    target_lab_id: int
    reason: str = "Manual load balancing"

class EmergencyRequest(BaseModel):
    patient_name: str
    age: int
    phone: str
    department_id: int
    triage_reason: str

class QueueItemResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    patient_token: int
    department_id: int
    department_name: str
    stage: str
    position: int
    status: str
    estimated_wait_mins: float
    priority_score: float
    entry_time: datetime

    class Config:
        from_attributes = True

class RecommendationResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    patient_token: int
    source_lab_name: str
    source_lab_queue: int = 18
    source_lab_wait: float = 32.0
    target_lab_id: int
    target_lab_name: str
    target_lab_queue: int = 6
    target_lab_wait: float = 11.0
    reason: str
    why_explanation: str
    wait_savings_mins: float
    status: str

    class Config:
        from_attributes = True

class MedicalRecordResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    patient_token: int
    doctor_notes: Optional[str] = None
    diagnosis: Optional[str] = None
    lab_tests_ordered: Optional[str] = None
    prescription_json: Optional[str] = None
    total_bill_amount: float = 0.0
    is_paid: bool = False
    payment_method: Optional[str] = None
    is_dispensed: bool = False
    pharmacist_notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AnalyticsOverview(BaseModel):
    patients_inside: int
    waiting_patients: int
    currently_serving_count: int
    emergency_cases_count: int
    total_patients_today: int
    avg_wait_time_mins: float
    current_wait_mins: float
    predicted_wait_mins: float
    wait_trend_risk: str = "HIGH"
    bottleneck_dept: str = "LAB A"
    bottleneck_current_queue: int = 18
    bottleneck_predicted_queue: int = 31
    bottleneck_prediction_mins: int = 30
    bottleneck_risk: str = "HIGH"
    recommendations_active_count: int
    department_stats: List[Any]

class LabResponse(BaseModel):
    id: int
    lab_name: str
    current_queue: int
    estimated_waiting_time: float
    capacity: int

    class Config:
        from_attributes = True

class LabAllocateRequest(BaseModel):
    patient_id: int
    lab_test_id: int
    available_lab_ids: List[int]

class PrescriptionItemSchema(BaseModel):
    medicine_id: int
    quantity: int

class PrescriptionCreateRequest(BaseModel):
    patient_id: int
    doctor_id: int
    diagnosis: Optional[str] = None
    items: List[PrescriptionItemSchema]

class PrescriptionItemResponse(BaseModel):
    id: int
    medicine_id: int
    medicine_name: str
    quantity: int
    price: float

    class Config:
        from_attributes = True

class PrescriptionResponse(BaseModel):
    id: int
    patient_id: int
    doctor_id: int
    diagnosis: Optional[str] = None
    status: str
    created_at: datetime
    items: List[PrescriptionItemResponse] = []

    class Config:
        from_attributes = True

class BillingCreateRequest(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    prescription_id: Optional[int] = None
    total_amount: float

class BillingResponse(BaseModel):
    id: int
    patient_id: int
    appointment_id: Optional[int] = None
    prescription_id: Optional[int] = None
    total_amount: float
    payment_status: str
    payment_method: Optional[str] = None
    payment_time: Optional[datetime] = None

    class Config:
        from_attributes = True

class NotificationRequest(BaseModel):
    patient_id: int
    type: str # APPOINTMENT_CONFIRMED, QUEUE_APPROACHING, TOKEN_CALLED, DELAY, EMERGENCY
    message: str

class NotificationResponse(BaseModel):
    id: int
    patient_id: int
    type: str
    message: str
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class QueueResponse(BaseModel):
    queue_length: int
    current_token: Optional[int] = None
    average_service_time: float = 15.0
    estimated_waiting_time: float = 0.0
    capacity: int = 20
    utilization: float = 0.0

