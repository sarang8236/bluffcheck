from pathlib import Path
from threading import Event
import time
import pytest
from fastapi.testclient import TestClient
from bluffcheck import api,labs
from bluffcheck.engine import analyze, execute
from bluffcheck.reports import store,export

ROOT=Path(__file__).resolve().parents[1]
HEAD={'X-BluffCheck-Local':'1'}
client=TestClient(api.app,base_url='http://localhost')

def test_intelligence_snapshot_and_pdf(tmp_path):
    project=tmp_path/'project';project.mkdir(); (project/'m.py').write_text('def allowed(age):\n    return age >= 18\n'); (project/'test_m.py').write_text('from m import allowed\ndef test_adult(): assert allowed(21)\n')
    r=analyze(project,operators=['comparison']); assert r['score']==0
    (project/'m.py').write_text('changed after analysis')
    data=labs.intelligence(r); assert data['sources']['m.py'].endswith('age >= 18\n')
    assert data['operators'][0]['score']==0 and data['lines']['m.py'][2][0]['status']=='survived'
    assert '17, 18, 19' in data['recommendations'][0]['advice']
    assert export(r,tmp_path/'report.pdf','pdf').read_bytes().startswith(b'%PDF')

def test_xray_relative_import_and_no_execution(tmp_path):
    pkg=tmp_path/'pkg';pkg.mkdir();(pkg/'__init__.py').write_text('');(pkg/'a.py').write_text('from . import b\nraise RuntimeError("do not execute")');(pkg/'b.py').write_text('def f(): return 1')
    result=labs.xray(tmp_path); assert {'source':'pkg/a.py','target':'pkg/b.py'} in result['edges']
    assert len(result['nodes'])==3
    assert next(n for n in result['nodes'] if n['id']=='pkg/b.py')['functions']==1
    with pytest.raises(ValueError): labs.xray(tmp_path,'..')

def test_case_outcomes(tmp_path):
    (tmp_path/'test_example.py').write_text('import pytest\ndef test_pass(): assert True\ndef test_fail(): assert False\n@pytest.mark.skip\ndef test_skip(): pass\n')
    result=execute(tmp_path,15,Event()); assert set(result['tests']['case_outcomes'].values())=={'passed','failed','skipped'}

def test_flaky_measured(tmp_path):
    # External counter intentionally survives copies to reproduce alternating outcomes.
    project=tmp_path/'project';project.mkdir();counter=tmp_path/'counter.txt'
    (project/'test_case.py').write_text(f'from pathlib import Path\ndef test_flip():\n    p=Path({str(counter)!r})\n    n=int(p.read_text()) if p.exists() else 0\n    p.write_text(str(n+1))\n    assert n%2==0\n')
    result=labs.flaky(project,3,15,Event(),lambda **kw:None)
    assert len(result['runs'])==3 and len(result['findings'])==1
    assert [o['outcome'] for o in result['findings'][0]['outcomes']]==['passed','failed','passed']

def test_benchmark_actual():
    r=labs.benchmark(ROOT/'examples'/'weak','.',15,1,Event(),lambda **kw:None)
    assert [x['workers'] for x in r['trials']]==[1,2,4]
    assert all(x['comparable'] and x['duration']>0 for x in r['trials'])
    assert r['trials'][0]['speedup']==1

def test_mirror_actual():
    r=labs.mirror(20,2,Event(),lambda **kw:None)
    assert r['mirror'] and r['status']=='completed' and r['selected']==2
    assert r['baseline']['tests']['passed']==5 and all(x['file']=='bluffcheck/engine.py' for x in r['results'])

def test_playground_api(tmp_path,monkeypatch):
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    payload={'kind':'playground','source':'def add(a,b): return a+b','tests':'from solution import add\ndef test_add(): assert add(2,3)==5','max_mutants':2}
    assert client.post('/api/v1/labs/jobs',json=payload,headers=HEAD).status_code==400
    payload['trust_project']=True
    assert client.post('/api/v1/labs/jobs',json=payload).status_code==403
    res=client.post('/api/v1/labs/jobs',json=payload,headers=HEAD); assert res.status_code==202
    ident=res.json()['id']; deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        j=client.get('/api/v1/labs/jobs/'+ident).json()
        if j['status']!='running': break
        time.sleep(.1)
    assert j['status']=='completed' and j['result']['score']==100
    assert client.get('/api/v1/analyses/'+ident+'/intelligence').status_code==200
    pdf=client.get('/api/v1/analyses/'+ident+'/export?format=pdf');assert pdf.headers['content-type']=='application/pdf' and pdf.content.startswith(b'%PDF')
    assert client.get('/assets/labs.js').status_code==200
