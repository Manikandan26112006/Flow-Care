import requests
r = requests.get('http://127.0.0.1:8000/api/patients')
print(r.status_code)
print(len(r.json()))
print(r.json()[0])
