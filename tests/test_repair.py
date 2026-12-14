import time
from threading import Event
from dataclasses import asdict
import ast
import pytest
from fastapi.testclient import TestClient
from bluffcheck.engine import analyze, plan, read_source
from bluffcheck.repair import repair, inputs_for
from bluffcheck import api
from bluffcheck.reports import store


def project(root,source='def eligible(age: int):\n    return age >= 18\n',tests='from eligibility import eligible\ndef test_adult(): assert eligible(21) is True\n'):
    root.mkdir();(root/'eligibility.py').write_text(source,encoding='utf-8');(root/'test_eligibility.py').write_text(tests,encoding='utf-8');return root

def evidence(root,operator='comparison'):
    m=next(x for x in plan(root)[0] if x.operator==operator)
    return {'status':'completed','project':'fixture','source_snapshots':{m.file:read_source(root/m.file)[0]},'results':[dict(asdict(m),status='survived')]},m.id

def test_boundary_search_and_verified_patch(tmp_path):
    root=project(tmp_path/'app');r=analyze(root,workers=2); m=next(x for x in r['results'] if x['operator']=='comparison' and x['status']=='survived'); before={p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}
    result=repair(root,r,m['id']);assert result['verified'],result;assert result['witness']['inputs']==[18];assert result['witness']['original']['value'] is True and result['witness']['mutant']['value'] is False
    assert result['before_original']['tests']['passed']==1 and result['after_original']['tests']['passed']==2
    assert result['after_mutant']['tests']['failures']==1 and 'assert actual == True' in result['test_code']
    assert result['patch'].startswith('diff --git ') and '+++ b/'+result['test_path'] in result['patch']
    assert {p.name:p.read_bytes() for p in root.iterdir() if p.is_file()}==before
    assert not (root/result['test_path']).exists()

def test_stale_and_tampered_evidence(tmp_path):
    root=project(tmp_path/'app');r,m=evidence(root);r['results'][0]['replacement']='(False)'
    with pytest.raises(ValueError,match='Mutation evidence'):repair(root,r,m)
    r,m=evidence(root);(root/'eligibility.py').write_text('def eligible(age): return False')
    with pytest.raises(ValueError,match='snapshot'):repair(root,r,m)

def test_no_witness_and_cancel(tmp_path):
    root=project(tmp_path/'app','def eligible(age: int):\n    return age + 0 - 0\n','from eligibility import eligible\ndef test_adult(): assert eligible(21)==21\n');r,m=evidence(root,'arithmetic')
    result=repair(root,r,m,limit=16);assert result['status']=='inconclusive' and not result['verified'] and 'patch' not in result
    cancel=Event();cancel.set();assert repair(root,r,m,cancel=cancel)['status']=='cancelled'

def test_mutant_already_killed(tmp_path):
    root=project(tmp_path/'app',tests='from eligibility import eligible\ndef test_adult(): assert eligible(18) is True\n');r,m=evidence(root)
    result=repair(root,r,m);assert not result['verified'] and 'no longer survives' in result['reason']

def test_unsupported_method_and_input_budget(tmp_path):
    root=project(tmp_path/'app','class C:\n    def eligible(self, age): return age >= 18\n','def test_x(): assert True\n');r,m=evidence(root)
    with pytest.raises(ValueError,match='top-level'):repair(root,r,m)
    fn=ast.parse('def f(x:int,y:bool): return x >= -10 and y').body[0];values=inputs_for(fn,fn.args.args,16)
    assert len(values)<=16 and len({repr(x) for x in values})==len(values)
    assert any(x[0]==-10 for x in values) and all(type(x[1]) is bool for x in values)

def test_repair_api_consent_and_real_job(tmp_path,monkeypatch):
    from uuid import uuid4
    root=project(tmp_path/'app');r,m=evidence(root);r.update(id=str(uuid4()),created_at=time.time(),project_path=str(root));monkeypatch.setattr(api,'HISTORY',tmp_path/'reports');store(r,api.HISTORY)
    c=TestClient(api.app,base_url='http://localhost');head={'X-BluffCheck-Local':'1'};payload={'project':str(root),'report_id':r['id'],'mutant_id':m}
    assert c.post('/api/v1/repairs',json=payload,headers=head).status_code==400
    payload['trust_project']=True
    assert c.post('/api/v1/repairs',json=payload).status_code==403
    response=c.post('/api/v1/repairs',json=payload,headers=head);assert response.status_code==202,response.text
    end=time.monotonic()+45
    while time.monotonic()<end:
        job=c.get('/api/v1/labs/jobs/'+response.json()['id']).json()
        if job['status']!='running':break
        time.sleep(.1)
    assert job['status']=='completed',job
    assert job['result']['verified'],job
    assert c.get('/assets/repair.js').status_code==200
