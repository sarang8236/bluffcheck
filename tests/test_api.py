import time
from pathlib import Path
from fastapi.testclient import TestClient
from bluffcheck import api

client=TestClient(api.app,base_url='http://localhost')
HEAD={'X-BluffCheck-Local':'1'}

def test_local_guard():
    assert client.get('/api/v1/health').status_code==200
    assert client.get('/api/v1/health',headers={'Host':'example.com'}).status_code==403
    assert client.get('/api/v1/health',headers={'Origin':'https://evil.example'}).status_code==403
    assert client.post('/api/v1/analyses',json={}).status_code==403
    assert client.post('/api/v1/analyses',json={'project':'.'},headers=HEAD).status_code==400
    assert client.get('/api/v1/analyses/not-a-uuid').status_code==404
    assert client.get('/').status_code==200
    assert client.get('/assets/app.js').status_code==200
    assert client.get('/assets/engine.py').status_code==404

def test_real_job(tmp_path,monkeypatch):
    monkeypatch.setattr(api,'HISTORY',tmp_path/'reports')
    project=Path(__file__).resolve().parents[1]/'examples'/'weak'
    res=client.post('/api/v1/analyses',headers=HEAD,json={'project':str(project),'trust_project':True,'max_mutants':1})
    assert res.status_code==202; ident=res.json()['id']; end=time.monotonic()+30
    while time.monotonic()<end:
        job=client.get('/api/v1/analyses/'+ident).json()
        if job['status']!='running': break
        time.sleep(.1)
    assert job['status']=='completed' and len(job['report']['results'])==1
    assert client.get('/api/v1/analyses').json()[0]['id']==ident
    assert client.get(f'/api/v1/analyses/{ident}/export').status_code==200
