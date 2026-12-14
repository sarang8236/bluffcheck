"""Regression tests for release hardening; no external services."""
import csv
import json
import uuid
from fastapi.testclient import TestClient
import pytest
from bluffcheck import api, __version__
from bluffcheck.engine import classify_execution
from bluffcheck.reports import store, export

@pytest.fixture
def client():
    return TestClient(api.app,base_url='http://localhost')

@pytest.mark.parametrize('host',['localhost:0','localhost:65536','localhost:evil','127.0.0.1:8765:other','localhost.example.com'])
def test_invalid_authority(client,host):
    assert client.get('/api/v1/health',headers={'Host':host}).status_code==403

def test_browser_security_headers(client):
    response=client.get('/')
    assert response.status_code==200 and 'v1.0.1' in response.text
    assert __version__=='1.0.1'
    assert "script-src 'self'" in response.headers['content-security-policy']
    assert 'unsafe-eval' not in response.headers['content-security-policy']
    assert response.headers['cross-origin-resource-policy']=='same-origin'
    assert client.get('/api/v1/health',headers={'Sec-Fetch-Site':'cross-site'}).status_code==403
    assert client.get('/api/v1/health',headers={'Origin':'null'}).status_code==403
    assert client.get('/api/v1/health',headers={'Origin':'http://localhost'}).status_code==200

def test_bounded_request(client,monkeypatch):
    monkeypatch.setattr(api,'MAX_BODY',128)
    h={'X-BluffCheck-Local':'1','Content-Type':'application/json'}
    assert client.post('/api/v1/projects/inspect',headers=h,content=b' '*129).status_code==413
    assert client.post('/api/v1/projects/inspect',headers=h,content=iter([b' '*70,b' '*70])).status_code==413
    assert client.post('/api/v1/projects/inspect',headers=h,json={'project':'.'}).status_code==200

def test_corrupt_history(client,tmp_path,monkeypatch):
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    invalid=str(uuid.uuid4()); (tmp_path/(invalid+'.json')).write_text('[]')
    r={'project':'ok','status':'completed','results':[],'score':None,'coverage':None,'counts':{},'eligible':0}
    store(r,tmp_path)
    assert client.get('/api/v1/analyses/'+invalid).status_code==409
    assert client.get('/api/v1/analyses/'+invalid+'/export').status_code==409
    assert [x['id'] for x in client.get('/api/v1/analyses').json()]==[r['id']]
    with pytest.raises(ValueError): store({'id':'../outside'},tmp_path)
    assert not (tmp_path.parent/'outside.json').exists()

def test_csv_and_html_export_escaping(tmp_path):
    data={'project':'<script>','status':'completed','score':0,'coverage':100,'eligible':1,'counts':{'survived':1},'results':[{'file':'  =1+1','original':'<script>alert(1)</script>','status':'survived'}]}
    out=export(data,tmp_path/'r.csv','csv')
    with out.open(newline='',encoding='utf-8') as f: assert next(csv.DictReader(f))['file']=="'  =1+1"
    out=export(data,tmp_path/'r.html','html'); assert '<script>' not in out.read_text() and '&lt;script&gt;' in out.read_text()

def test_new_failure_identity_is_unresolved():
    before={'tests':{'tests':1,'case_ids':['a'],'case_outcomes':{'a':'passed'}}}
    after={'state':'completed','exit_code':1,'tests':{'tests':1,'failures':1,'errors':0,'case_ids':['b'],'case_outcomes':{'b':'failed'}}}
    assert classify_execution(after,before)=='execution_error'
    after['tests'].update(case_ids=['a'],case_outcomes={'a':'failed'})
    assert classify_execution(after,before)=='killed'

def test_bounded_finished_job_memory(monkeypatch):
    old={str(i):{'status':'completed'} for i in range(12)}
    old['running']={'status':'running'}
    monkeypatch.setattr(api,'JOBS',old);monkeypatch.setattr(api,'LAB_JOBS',{})
    api.prune_jobs()
    assert len(old)==9 and 'running' in old and '0' not in old and '11' in old
