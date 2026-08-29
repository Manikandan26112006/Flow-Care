import requests, json
url='http://127.0.0.1:8000/api/patients/stage'
body = {
    "patient_id": 14,
    "next_stage": "WAITING_BILLING",
    "diagnosis": "Test diag",
    "prescription_json": json.dumps([{"name": "Paracetamol 500mg", "qty": 2}]),
    "bill_amount": 12.5
}
res = requests.post(url, json=body)
print(res.status_code)
try:
    print(res.json())
except Exception:
    print(res.text)
