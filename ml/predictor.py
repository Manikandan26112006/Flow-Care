import os
import datetime
import joblib
import pandas as pd
import numpy as np

class HospitalFlowPredictor:
    def __init__(self):
        models_dir = os.path.join(os.path.dirname(__file__), "models")
        reg_path = os.path.join(models_dir, "wait_time_model.pkl")
        clf_path = os.path.join(models_dir, "bottleneck_model.pkl")
        cols_path = os.path.join(models_dir, "feature_columns.pkl")

        if os.path.exists(reg_path) and os.path.exists(clf_path) and os.path.exists(cols_path):
            self.reg_model = joblib.load(reg_path)
            self.clf_model = joblib.load(clf_path)
            self.feature_cols = joblib.load(cols_path)
            self.loaded = True
            print("[ML Predictor] Successfully loaded pre-trained models.")
        else:
            self.loaded = False
            print("[ML Predictor] Warning: Models not found, using algorithmic fallback.")

    def _prepare_features(self, hour: int, day: int, dept_code: str, triage_priority: int,
                           queue_len: int, staff: int, avg_service_time: float,
                           patients_in_service: int = 0, emergency_load: int = 0,
                           recent_arrival_rate: float = 0.0):
        row = {
            "time_of_day": hour,
            "day_of_week": day,
            "triage_priority": triage_priority,
            "queue_length": queue_len,
            "average_service_time": avg_service_time,
            "active_doctors": max(1, staff),
            "patients_in_service": patients_in_service,
            "emergency_load": emergency_load,
            "recent_arrival_rate": recent_arrival_rate
        }
        
        # Add dummy encoded dept_code columns
        for col in self.feature_cols:
            if col.startswith("department_"):
                dept = col.replace("department_", "")
                row[col] = 1 if dept == dept_code else 0

        df = pd.DataFrame([row])
        # Ensure all columns exist in order
        for col in self.feature_cols:
            if col not in df.columns:
                df[col] = 0

        return df[self.feature_cols]

    def predict_wait_time(self, dept_code: str, queue_len: int, active_staff: int = 2,
                          triage_priority: int = 4, avg_service_time: float = 12.0,
                          patients_in_service: int = 0, emergency_load: int = 0,
                          recent_arrival_rate: float = 0.0, time_of_day: int | None = None,
                          day_of_week: int | None = None) -> float:
        details = self.predict_wait_details(
            dept_code, queue_len, active_staff, triage_priority, avg_service_time,
            patients_in_service, emergency_load, recent_arrival_rate,
            time_of_day, day_of_week
        )
        return details["predicted_wait_minutes"]

    def predict_wait_details(self, dept_code: str, queue_len: int, active_staff: int = 2,
                             triage_priority: int = 4, avg_service_time: float = 12.0,
                             patients_in_service: int = 0, emergency_load: int = 0,
                             recent_arrival_rate: float = 0.0, time_of_day: int | None = None,
                             day_of_week: int | None = None) -> dict:
        now = datetime.datetime.now()
        hour = now.hour if time_of_day is None else time_of_day
        day = now.weekday() if day_of_week is None else day_of_week

        if self.loaded:
            try:
                X = self._prepare_features(hour, day, dept_code, triage_priority, queue_len, active_staff, avg_service_time, patients_in_service, emergency_load, recent_arrival_rate)
                predictions = np.array([model.predict(X.to_numpy())[0] for model in self.reg_model.estimators_])
                pred = max(1.0, round(float(predictions.mean()), 1))
                uncertainty = float(predictions.std())
                confidence = max(0.35, min(0.98, 1.0 - uncertainty / max(pred, 1.0)))
                risk = "HIGH" if pred >= 35 or emergency_load >= 2 else ("MEDIUM" if pred >= 20 else "LOW")
                return {"predicted_wait_minutes": pred, "confidence": round(confidence, 2), "risk": risk}
            except Exception as e:
                print(f"[ML Predictor Error] {e}")

        # Fallback heuristic
        triage_mult = {1: 0.1, 2: 0.4, 3: 0.8, 4: 1.1}.get(triage_priority, 1.0)
        est = (queue_len * avg_service_time / max(1, active_staff)) * triage_mult
        est += emergency_load * avg_service_time * 0.35 + recent_arrival_rate * avg_service_time * 0.25
        pred = max(1.0, round(est, 1))
        return {"predicted_wait_minutes": pred, "confidence": 0.65, "risk": "HIGH" if pred >= 35 else ("MEDIUM" if pred >= 20 else "LOW")}

    def predict_bottleneck_risk(self, dept_code: str, queue_len: int, active_staff: int = 2,
                                avg_service_time: float = 12.0) -> dict:
        now = datetime.datetime.now()
        hour = now.hour
        day = now.weekday()

        if self.loaded:
            try:
                X = self._prepare_features(hour, day, dept_code, 4, queue_len, active_staff, avg_service_time)
                proba = self.clf_model.predict_proba(X)[0][1]
                risk_level = "CRITICAL" if proba > 0.75 else ("HIGH" if proba > 0.50 else ("MODERATE" if proba > 0.25 else "LOW"))
                return {
                    "bottleneck_probability": round(float(proba), 2),
                    "risk_level": risk_level,
                    "is_bottleneck": bool(proba > 0.5)
                }
            except Exception as e:
                print(f"[ML Predictor Error] {e}")

        is_bn = queue_len > 15
        risk = "HIGH" if queue_len > 15 else ("MODERATE" if queue_len > 8 else "LOW")
        return {
            "bottleneck_probability": 0.8 if is_bn else 0.2,
            "risk_level": risk,
            "is_bottleneck": is_bn
        }

# Global Singleton Predictor Instance
flow_predictor = HospitalFlowPredictor()
