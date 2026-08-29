import requests
url='http://127.0.0.1:8000/api/patients/stage'
body = {"patient_id":14, "next_stage":"ARRIVED"}
res = requests.post(url, json=body)
print(res.status_code)
print(res.text)
