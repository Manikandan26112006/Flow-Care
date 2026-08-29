import datetime
from datetime import date
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.db.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default="PATIENT") # ADMIN, PATIENT, ASSISTANT, BILLING
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patients = relationship("Patient", back_populates="user")
    doctors = relationship("Doctor", back_populates="user")
    emergency_events = relationship("EmergencyEvent", back_populates="assistant")

class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), unique=True, index=True, nullable=False) # e.g. OPD_CARDIO, LAB_BLOOD, LAB_XRAY, BILLING, PHARMACY
    dept_type = Column(String(50), nullable=False) # OPD, LAB, BILLING, PHARMACY
    location = Column(String(100), nullable=False) # Room/Floor
    total_capacity = Column(Integer, default=20)
    active_staff = Column(Integer, default=2)
    avg_service_time_mins = Column(Float, default=15.0)
    is_active = Column(Boolean, default=True)

    doctors = relationship("Doctor", back_populates="department")
    queue_items = relationship("QueueItem", back_populates="department")
    appointments = relationship("Appointment", back_populates="department")
    queues = relationship("Queue", back_populates="department")
    resource_allocations = relationship("ResourceAllocation", back_populates="department")

class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    name = Column(String(100), nullable=False)
    specialization = Column(String(100), nullable=False)
    room_number = Column(String(50), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    status = Column(String(50), default="AVAILABLE") # AVAILABLE, IN_CONSULT, ON_BREAK
    avg_consult_time_mins = Column(Float, default=12.0)

    user = relationship("User", back_populates="doctors")
    department = relationship("Department", back_populates="doctors")
    patients = relationship("Patient", back_populates="assigned_doctor")
    appointments = relationship("Appointment", back_populates="doctor")
    prescriptions = relationship("Prescription", back_populates="doctor")

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    token_id = Column(Integer, index=True, nullable=False) # daily sequential token: 1,2,3...
    full_name = Column(String(100), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(20), default="Other")
    phone = Column(String(30), nullable=False)
    email = Column(String(100), nullable=True)
    
    # Journey Stage: CHECKED_IN, WAITING_DOCTOR, IN_DOCTOR_CONSULT, WAITING_LAB, IN_LAB, WAITING_BILLING, WAITING_PHARMACY, COMPLETED
    stage = Column(String(50), default="CHECKED_IN", index=True)
    
    # Triage: 1-EMERGENCY, 2-HIGH, 3-MEDIUM, 4-LOW
    triage_priority = Column(Integer, default=4)
    
    current_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    assigned_doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    # Lab assignments and QR codes removed for minimal prototype
    emergency_flag = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="patients")
    assigned_doctor = relationship("Doctor", back_populates="patients", foreign_keys=[assigned_doctor_id])
    current_department = relationship("Department", foreign_keys=[current_department_id])
    # assigned_lab relationship removed
    
    queue_items = relationship("QueueItem", back_populates="patient", cascade="all, delete-orphan")
    records = relationship("MedicalRecord", back_populates="patient", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="patient")
    queues = relationship("Queue", back_populates="patient")
    prescriptions = relationship("Prescription", back_populates="patient")
    billing = relationship("Billing", back_populates="patient")
    notifications = relationship("Notification", back_populates="patient")

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    booking_date = Column(String(50), nullable=False)
    expected_time_window = Column(String(100), nullable=True)
    token_number = Column(Integer, nullable=True)
    status = Column(String(50), default="SCHEDULED") # SCHEDULED, COMPLETED, CANCELLED

    patient = relationship("Patient", back_populates="appointments")
    department = relationship("Department", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
    token = relationship("Token", uselist=False, back_populates="appointment")
    billing = relationship("Billing", back_populates="appointment")

class Token(Base):
    __tablename__ = "tokens"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    token_number = Column(Integer, index=True, nullable=False)
    token_date = Column(Date, default=date.today, nullable=False)
    status = Column(String(50), default="ISSUED") # ISSUED, ACTIVE, COMPLETED, CANCELLED
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    appointment = relationship("Appointment", back_populates="token")
    queues = relationship("Queue", back_populates="token")

class QueueItem(Base):
    __tablename__ = "queue_items"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    
    stage = Column(String(50), nullable=False)
    position = Column(Integer, default=1)
    status = Column(String(50), default="WAITING") # WAITING, IN_SERVICE, REROUTED, SKIPPED, COMPLETED
    
    estimated_wait_mins = Column(Float, default=10.0)
    priority_score = Column(Float, default=1.0)
    
    entry_time = Column(DateTime, default=datetime.datetime.utcnow)
    called_time = Column(DateTime, nullable=True)
    complete_time = Column(DateTime, nullable=True)

    patient = relationship("Patient", back_populates="queue_items")
    department = relationship("Department", back_populates="queue_items")
    doctor = relationship("Doctor")

class Queue(Base):
    __tablename__ = "queues"

    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    token_id = Column(Integer, ForeignKey("tokens.id"), nullable=True)
    entry_time = Column(DateTime, default=datetime.datetime.utcnow)
    called_time = Column(DateTime, nullable=True)
    completed_time = Column(DateTime, nullable=True)
    status = Column(String(50), default="WAITING") # WAITING, CALLING, SERVING, COMPLETED, SKIPPED
    estimated_wait_mins = Column(Float, default=10.0)
    priority_score = Column(Float, default=1.0)

    department = relationship("Department", back_populates="queues")
    patient = relationship("Patient", back_populates="queues")
    token = relationship("Token", back_populates="queues")

# Lab and LabTest models removed for minimal prototype

class Prescription(Base):
    __tablename__ = "prescriptions"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=False)
    diagnosis = Column(Text, nullable=True)
    status = Column(String(50), default="PENDING") # PENDING, SENT_TO_PHARMACY, DISPENSED
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="prescriptions")
    doctor = relationship("Doctor", back_populates="prescriptions")
    prescription_items = relationship("PrescriptionItem", back_populates="prescription", cascade="all, delete-orphan")
    billing = relationship("Billing", back_populates="prescription")

class PrescriptionItem(Base):
    __tablename__ = "prescription_items"

    id = Column(Integer, primary_key=True, index=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("medicines.id"), nullable=False)
    quantity = Column(Integer, default=1)

    prescription = relationship("Prescription", back_populates="prescription_items")
    medicine = relationship("Medicine", back_populates="prescription_items")

class Medicine(Base):
    __tablename__ = "medicines"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(String(100), nullable=False) # Syrup, Tablet, Capsule, Injection
    price = Column(Float, default=10.0)
    stock = Column(Integer, default=100)

    prescription_items = relationship("PrescriptionItem", back_populates="medicine")

class Billing(Base):
    __tablename__ = "billing"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=True)
    prescription_id = Column(Integer, ForeignKey("prescriptions.id"), nullable=True)
    total_amount = Column(Float, default=0.0)
    payment_status = Column(String(50), default="UNPAID") # UNPAID, PAID
    payment_method = Column(String(50), nullable=True) # Credit Card, Cash, UPI, Health Insurance
    payment_time = Column(DateTime, nullable=True)

    patient = relationship("Patient", back_populates="billing")
    appointment = relationship("Appointment", back_populates="billing")
    prescription = relationship("Prescription", back_populates="billing")

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    type = Column(String(50), nullable=False) # APPOINTMENT_CONFIRMED, QUEUE_APPROACHING, TOKEN_CALLED, DELAY, EMERGENCY
    message = Column(Text, nullable=False)
    status = Column(String(50), default="SENT") # SENT, READ
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="notifications")

class EmergencyEvent(Base):
    __tablename__ = "emergency_events"

    id = Column(Integer, primary_key=True, index=True)
    assistant_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    description = Column(Text, nullable=False)
    severity = Column(String(50), default="HIGH")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    assistant = relationship("User", back_populates="emergency_events")

class ResourceAllocation(Base):
    __tablename__ = "resource_allocations"

    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)
    resource_name = Column(String(100), nullable=False)
    quantity = Column(Integer, default=1)
    status = Column(String(50), default="ALLOCATED")

    department = relationship("Department", back_populates="resource_allocations")

class LabRecommendation(Base):
    __tablename__ = "lab_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    target_lab_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    target_lab_name = Column(String(100), nullable=True)
    patient_name = Column(String(100), nullable=True)
    reason = Column(Text, nullable=True)
    wait_savings_mins = Column(Float, default=0.0)
    status = Column(String(50), default="PENDING")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient")


class MedicalRecord(Base):
    __tablename__ = "medical_records"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    doctor_notes = Column(Text, nullable=True)
    diagnosis = Column(String(255), nullable=True)
    lab_tests_ordered = Column(String(255), nullable=True) # e.g. Blood Test, X-Ray
    prescription_json = Column(Text, nullable=True) # JSON string of medicines & dosage
    
    total_bill_amount = Column(Float, default=0.0)
    is_paid = Column(Boolean, default=False)
    payment_method = Column(String(50), nullable=True)
    
    is_dispensed = Column(Boolean, default=False)
    pharmacist_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    patient = relationship("Patient", back_populates="records")
