from pathlib import Path
from fastapi.testclient import TestClient
from bluffcheck import api
from bluffcheck.insights import inspect_project, report_insights
import pytest

client=TestClient(api.app,base_url='http://localhost')
HEAD={'X-BluffCheck-Local':'1'}

def test_inspection_is_read_only(tmp_path):
    (tmp_path/'module.py').write_text('raise RuntimeError("must not execute")')
    (tmp_path/'test_module.py').write_text('raise RuntimeError("must not execute")')
    (tmp_path/'pyproject.toml').write_text('')
    v=tmp_path/'.venv';v.mkdir();(v/'extra.py').write_text('')
    r=client.post('/api/v1/projects/inspect',headers=HEAD,json={'project':str(tmp_path)})
    assert r.status_code==200
    assert r.json()['source_files']==1 and r.json()['test_files']==1
    assert r.json()['configuration']==['pyproject.toml']
    assert client.post('/api/v1/projects/inspect',headers=HEAD,json={'project':str(tmp_path),'scope':'..'}).status_code==400
    assert client.post('/api/v1/projects/inspect',json={'project':str(tmp_path)}).status_code==403

def test_file_findings():
    files=report_insights({'results':[{'file':'a.py','status':s} for s in ['killed','survived','not_covered','timed_out']]+[{'file':'b.py','status':'killed'}]})
    assert files[0]['file']=='a.py' and files[0]['score']==33.33 and files[0]['unresolved']==1
    assert files[1]['score']==100

def test_inspection_missing_folder(tmp_path):
    with pytest.raises(ValueError): inspect_project(tmp_path/'missing')

def test_inspection_truncation(tmp_path):
    (tmp_path/'a.py').write_text('')
    assert inspect_project(tmp_path,limit=1)['truncated']

def test_customer_report_insights(tmp_path,monkeypatch):
    from bluffcheck.reports import store
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    report={'project':'app','project_path':'/local/app','status':'completed','results':[{'file':'a.py','status':'survived'}],'score':0,'coverage':100,'configuration':{'scope':'.'},'scoring_policy':'test'}
    store(report,tmp_path)
    assert client.get('/api/v1/analyses').json()[0]['project_path']=='/local/app'
    assert client.get('/api/v1/analyses/'+report['id']+'/insights').json()['files'][0]['survived']==1
    assert client.get('/api/v1/analyses/not-valid/insights').status_code==404
