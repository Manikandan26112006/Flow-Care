import os
import random
import pandas as pd
import numpy as np

def generate_hospital_dataset(output_path: str, n_samples: int = 5000):
    """
    Generates a realistic synthetic hospital flow dataset for ML training.
    Features modelled: queue length, service time, active doctors,
    patients in service, time/day, department, emergency load, and
    recent arrival rate.

    Target:
    - actual_wait_mins (regression target)
    - is_bottleneck (1 if actual_wait_mins > 30 else 0)
    """
    np.random.seed(42)
    random.seed(42)

    dept_codes = [
        "OPD_CARDIO", "OPD_ORTHO", "OPD_GENERAL", 
        "LAB_BLOOD", "LAB_XRAY", "LAB_MRI", 
        "BILLING", "PHARMACY"
    ]

    records = []

    for _ in range(n_samples):
        probs = np.array([0.01, 0.01, 0.01, 0.01, 0.01, 0.02, 0.03, 0.08, 0.12, 0.12, 0.11, 0.10, 0.08, 0.07, 0.06, 0.05, 0.04, 0.04, 0.03, 0.02, 0.02, 0.01, 0.01, 0.01])
        probs = probs / probs.sum()
        hour = np.random.choice(range(24), p=probs)
        day = np.random.randint(0, 7)
        dept = np.random.choice(dept_codes)
        triage = np.random.choice([1, 2, 3, 4], p=[0.05, 0.15, 0.35, 0.45])
        
        # Base queue size influenced by time of day
        peak_factor = 2.5 if 9 <= hour <= 13 else (1.8 if 14 <= hour <= 17 else 0.8)
        queue_len = int(np.random.poisson(lam=8 * peak_factor))
        queue_len = max(0, min(50, queue_len))

        staff = np.random.randint(1, 6)
        patients_in_service = np.random.randint(0, max(1, staff + 1))
        emergency_load = np.random.binomial(4, 0.12 if triage > 1 else 0.45)
        recent_arrival_rate = round(max(0.1, np.random.normal(3.5 if 9 <= hour <= 17 else 1.8, 1.2)), 2)
        
        if "OPD" in dept:
            base_service = 12.0
        elif "LAB" in dept:
            base_service = 15.0 if "MRI" in dept else (8.0 if "BLOOD" in dept else 10.0)
        else:
            base_service = 5.0

        service_time = round(np.random.normal(base_service, 2.0), 1)
        service_time = max(3.0, service_time)

        # Wait time calculation formula with non-linear congestion & priority adjustments
        # Higher priority (triage 1, 2) gets lower wait time factor
        triage_multiplier = {1: 0.1, 2: 0.4, 3: 0.8, 4: 1.1}[triage]
        
        effective_capacity = max(1, staff - patients_in_service * 0.25)
        raw_wait = (queue_len * service_time / effective_capacity) * triage_multiplier
        raw_wait += emergency_load * service_time * 0.35
        raw_wait += recent_arrival_rate * service_time * 0.25
        noise = np.random.normal(0, 3.0)
        actual_wait = max(1.0, round(raw_wait + noise, 1))

        projected_queue = queue_len + recent_arrival_rate * 0.5 - effective_capacity * 0.5
        is_bottleneck = 1 if (actual_wait > 25.0 or projected_queue > 18 or emergency_load >= 2) else 0

        records.append({
            "time_of_day": hour,
            "day_of_week": day,
            "department": dept,
            "queue_length": queue_len,
            "average_service_time": service_time,
            "active_doctors": staff,
            "patients_in_service": patients_in_service,
            "emergency_load": emergency_load,
            "recent_arrival_rate": recent_arrival_rate,
            "triage_priority": triage,
            "actual_wait_mins": actual_wait,
            "is_bottleneck": is_bottleneck
        })

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[ML Data Generator] Generated {len(df)} synthetic records to {output_path}")

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "data", "synthetic_hospital_flow.csv")
    generate_hospital_dataset(out)
