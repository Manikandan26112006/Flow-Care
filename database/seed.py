import sys
import os
import random
import datetime
import json

# Add backend directory to sys.path
backend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend")
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

from app.db.database import Base, engine, SessionLocal
from app.db.models import (
    User, Department, Doctor, Patient, Token, QueueItem, 
    Queue, Medicine, MedicalRecord
)

def seed_database():
    print("[Seed] Dropping and re-creating database tables...")
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("[Seed] Seeding Roles & Staff Users...")
        staff_data = [
            {"username": "admin", "email": "admin@flowcare.com", "password_hash": "admin123", "role": "ADMIN"},
            {"username": "assistant", "email": "assistant@flowcare.com", "password_hash": "assistant123", "role": "ASSISTANT"},
            {"username": "billing", "email": "billing@flowcare.com", "password_hash": "billing123", "role": "BILLING"},
        ]
        for s in staff_data:
            u = User(**s)
            db.add(u)
            db.commit()

        print("[Seed] Seeding 2 Active Departments...")
        departments_data = [
            {"name": "General Medicine", "code": "OPD_GENERAL", "dept_type": "OPD", "location": "Floor 1, Block A", "total_capacity": 30, "active_staff": 3, "avg_service_time_mins": 10.0},
            {"name": "Cardiology", "code": "OPD_CARDIO", "dept_type": "OPD", "location": "Floor 1, Block B", "total_capacity": 20, "active_staff": 2, "avg_service_time_mins": 15.0},
            {"name": "Central Billing Desk", "code": "BILLING", "dept_type": "BILLING", "location": "Ground Floor Lobby", "total_capacity": 40, "active_staff": 2, "avg_service_time_mins": 4.0},
            {"name": "Hospital Pharmacy Counter", "code": "PHARMACY", "dept_type": "PHARMACY", "location": "Ground Floor Exit", "total_capacity": 40, "active_staff": 2, "avg_service_time_mins": 3.0},
        ]

        dept_objs = {}
        for d_data in departments_data:
            dept = Department(**d_data)
            db.add(dept)
            db.commit()
            db.refresh(dept)
            dept_objs[dept.code] = dept

        print("[Seed] Seeding Doctors...")
        doctors_data = [
            {"name": "Dr. David Chen", "specialization": "General Physician", "room_number": "101A", "department_id": dept_objs["OPD_GENERAL"].id, "avg_consult_time_mins": 10.0},
            {"name": "Dr. Priya Sharma", "specialization": "General Physician", "room_number": "101B", "department_id": dept_objs["OPD_GENERAL"].id, "avg_consult_time_mins": 10.0},
            {"name": "Dr. Sarah Jenkins", "specialization": "Cardiologist", "room_number": "102A", "department_id": dept_objs["OPD_CARDIO"].id, "avg_consult_time_mins": 15.0},
        ]

        doctor_objs = []
        for doc_data in doctors_data:
            doc = Doctor(**doc_data)
            db.add(doc)
            db.commit()
            db.refresh(doc)
            doctor_objs.append(doc)

        print("[Seed] Seeding Medicines...")
        medicines_list = [
            {"name": "Paracetamol 500mg", "type": "Tablet", "price": 3.00, "stock": 500},
            {"name": "Amoxicillin 250mg", "type": "Capsule", "price": 12.50, "stock": 250},
            {"name": "Ibuprofen 400mg", "type": "Tablet", "price": 4.50, "stock": 300},
            {"name": "Cetirizine 10mg", "type": "Tablet", "price": 2.20, "stock": 400},
            {"name": "Metformin 500mg", "type": "Tablet", "price": 6.80, "stock": 600},
            {"name": "Atorvastatin 10mg", "type": "Tablet", "price": 15.00, "stock": 180},
            {"name": "Omeprazole 20mg", "type": "Capsule", "price": 9.30, "stock": 350},
            {"name": "Vitamin C 500mg", "type": "Tablet", "price": 5.00, "stock": 1000},
            {"name": "Cough Syrup 100ml", "type": "Syrup", "price": 8.50, "stock": 120},
            {"name": "Amlodipine 5mg", "type": "Tablet", "price": 7.20, "stock": 200},
            {"name": "Pantoprazole 40mg", "type": "Tablet", "price": 10.50, "stock": 280},
            {"name": "Azithromycin 500mg", "type": "Tablet", "price": 18.00, "stock": 150},
        ]
        med_objs = []
        for m_data in medicines_list:
            med = Medicine(**m_data)
            db.add(med)
            db.commit()
            db.refresh(med)
            med_objs.append(med)

        print("[Seed] Generating realistic patients with daily sequential tokens (1, 2, 3...)...")
        first_names = ["John", "Mary", "Robert", "Patricia", "James", "Jennifer", "Michael", "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen"]
        last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Garcia", "Rodriguez", "Wilson", "Martinez", "Anderson", "Taylor", "Thomas", "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White"]

        for i in range(1, 31):
            fname = random.choice(first_names)
            lname = random.choice(last_names)
            full_name = f"{fname} {lname}"
            age = random.randint(18, 80)
            gender = random.choice(["Male", "Female"])
            phone = f"+91 {random.randint(9000000000, 9999999999)}"
            triage_priority = random.choice([2, 3, 4])
            token_num = i # Clean daily sequential token: 1, 2, 3...

            if i <= 10:
                stage = "CHECKED_IN"
                dept = dept_objs["OPD_GENERAL"]
            elif i <= 15:
                stage = "IN_DOCTOR_CONSULT"
                dept = dept_objs["OPD_CARDIO"] if i % 2 == 0 else dept_objs["OPD_GENERAL"]
            elif i <= 22:
                stage = "WAITING_PHARMACY"
                dept = dept_objs["PHARMACY"]
            else:
                stage = "COMPLETED"
                dept = dept_objs["PHARMACY"]

            doc = random.choice(doctor_objs) if dept.dept_type == "OPD" else doctor_objs[0]

            p = Patient(
                token_id=token_num,
                full_name=full_name,
                age=age,
                gender=gender,
                phone=phone,
                stage=stage,
                triage_priority=triage_priority,
                current_department_id=dept.id,
                assigned_doctor_id=doc.id if doc else None,
                emergency_flag=False
            )
            db.add(p)
            db.commit()
            db.refresh(p)

            tok = Token(
                token_number=token_num,
                token_date=datetime.date.today(),
                status="ACTIVE" if stage == "IN_DOCTOR_CONSULT" else ("COMPLETED" if stage == "COMPLETED" else "ISSUED")
            )
            db.add(tok)
            db.commit()

            status_str = "IN_SERVICE" if stage == "IN_DOCTOR_CONSULT" else ("COMPLETED" if stage == "COMPLETED" else "WAITING")
            qi = QueueItem(
                patient_id=p.id,
                department_id=dept.id,
                doctor_id=doc.id if doc else None,
                stage=stage,
                position=i,
                status=status_str,
                estimated_wait_mins=float(i * 5),
                priority_score=float(5 - triage_priority)
            )
            db.add(qi)
            db.commit()

            if stage in ["WAITING_PHARMACY", "COMPLETED"]:
                med1 = random.choice(med_objs)
                med2 = random.choice(med_objs)
                total_amt = float(med1.price * 2 + med2.price)
                pres_list = [
                    {"medicine": med1.name, "quantity": 2, "price": med1.price},
                    {"medicine": med2.name, "quantity": 1, "price": med2.price}
                ]
                mr = MedicalRecord(
                    patient_id=p.id,
                    doctor_notes="Patient consulted for general health evaluation.",
                    diagnosis="General Health & Routine Checkup",
                    prescription_json=json.dumps(pres_list),
                    total_bill_amount=total_amt,
                    is_paid=(stage == "COMPLETED"),
                    payment_method="UPI" if stage == "COMPLETED" else None,
                    is_dispensed=(stage == "COMPLETED"),
                    pharmacist_notes="Medicines dispensed." if stage == "COMPLETED" else None
                )
                db.add(mr)
                db.commit()

        print("[Seed] 30 patients seeded with daily tokens (1..30), 2 departments, and billing records!")

    except Exception as e:
        db.rollback()
        print(f"[Seed Error] {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
