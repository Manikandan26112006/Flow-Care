import requests
js=requests.get('http://127.0.0.1:8000/api/billing/pending').json()
found=[r for r in js if r['patient_id']==14]
print('found', len(found))
if found:
    print(found[0])
