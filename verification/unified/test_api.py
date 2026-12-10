import os,tempfile,sys
os.environ['GRIDSENTRA_DATA_DIR']=tempfile.mkdtemp();sys.path.insert(0,os.getcwd())
from professional_api import app
from fastapi.testclient import TestClient
c=TestClient(app,base_url='http://127.0.0.1:8530',client=('127.0.0.1',12345))
for org in ['KENGEN','INDUSTRIAL']:
 site=c.get('/api/sites/'+org).json()[0]['id'];d=c.get(f'/api/twin/{org}/{site}?industrial={org=="INDUSTRIAL"}').json()
 for k,id in d['mapping'].items():
  r=c.get(f'/api/equipment/{org}/{site}/{id}');assert r.status_code==200,(k,id,r.text);assert r.json()['asset']['id']==id
 print(org,len(d['mapping']),'equipment routes passed')
 assert c.get(f'/api/equipment/{org}/{site}/missing').status_code==404
 for k in ['pdf','docx','xlsx','csv']:
  r=c.get(f'/api/report/{org}/{site}/{k}');assert r.status_code==200 and len(r.content)>100
 print(org,'four report exports passed')
