import json
from urllib import request, error
url = 'http://127.0.0.1:8000/api/patients/stage'
body = {
    "patient_id": 1,
    "next_stage": "WAITING_BILLING",
    "diagnosis": "Test diag",
    "prescription_json": json.dumps([{"name": "Paracetamol 500mg", "qty": 2}]),
    "bill_amount": 12.5
}
req = request.Request(url, data=json.dumps(body).encode('utf-8'), headers={'Content-Type': 'application/json'})
try:
    with request.urlopen(req) as resp:
        print(resp.status)
        print(resp.read().decode())
except error.HTTPError as e:
    print('HTTPError', e.code)
    print(e.read().decode())
except Exception as e:
    print('ERR', e)
