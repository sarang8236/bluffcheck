import json
import time
from pathlib import Path
from threading import Event
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient
from bluffcheck import arena, api

SOURCE='def eligible(age):\n    return age >= 18\n'
WEAK='from solution import eligible\ndef test_adult():\n    assert eligible(21) is True\n'
STRONG='from solution import eligible\ndef test_edges():\n    assert eligible(17) is False\n    assert eligible(18) is True\n    assert eligible(19) is True\n'

def req(**kwargs):
    values=dict(source=SOURCE,entrants=[dict(label='Weak',tests=WEAK),dict(label='Strong',tests=STRONG)],trust_project=True,timeout=20,max_mutants=10)
    values.update(kwargs);return arena.ArenaRequest(**values)


def test_real_arena_same_plan_and_distinguishes_suites():
    r=arena.compare(req())
    assert r['status']=='completed' and r['ranked_count']==2 and r['selected_mutants']==4
    a,b=r['entrants'];assert a['mean_score']==25 and b['mean_score']==100 and b['rank']==1 and a['rank']==2
    assert a['trials'][0]['coverage']==b['trials'][0]['coverage']==100
    assert set(a['trials'][0]['statuses'])==set(b['trials'][0]['statuses'])=={m['id'] for m in r['plan']}
    assert r['source_sha256']==arena.sha(SOURCE) and r['prompt_sha256']==arena.sha(r['prompt'])


def test_bad_suite_not_ranked_and_other_entrant_runs():
    r=arena.compare(req(entrants=[dict(label='broken',tests='def test_fail():\n    assert False\n'),dict(label='strong',tests=STRONG)],max_mutants=1))
    assert r['entrants'][0]['status']=='incomplete' and 'rank' not in r['entrants'][0]
    assert r['entrants'][0]['trials'][0]['status']=='baseline_failed'
    assert r['entrants'][1]['rank']==1


def test_validation_and_cancel():
    for payload in [req(trust_project=False),req(source='def :'),req(entrants=[dict(label='A',tests=WEAK),dict(label=' a ',tests=STRONG)]),req(entrants=[dict(label='A',tests=' '),dict(label='B',tests=STRONG)]),req(entrants=[dict(label='model',kind='ollama',model='m'),dict(label='B',tests=STRONG)])]:
        with pytest.raises(ValueError):arena.validate(payload)
    e=Event();e.set();r=arena.compare(req(),e);assert r['status']=='cancelled' and not r['entrants']
    with pytest.raises(ValueError):arena.compare(req(source='pass\n'))


def test_fixed_denominator_and_plan_mismatch():
    def report(rows):return {'status':'completed','results':rows,'counts':{'killed':1,'timed_out':1},'score':100}
    r=arena.trial_summary(report([dict(id='a',status='killed'),dict(id='b',status='timed_out')]),['a','b'])
    assert r['score'] is None and r['detection_floor']==50 and r['unresolved']==1 and r['engine_score']==100
    r=arena.trial_summary(report([dict(id='a',status='killed'),dict(id='c',status='survived')]),['a','b'])
    assert not r['matched_plan'] and r['score'] is None and r['detection_floor'] is None


def test_ollama_review_and_generation_failure(monkeypatch):
    monkeypatch.setattr(arena,'ollama_generate',lambda *a:(STRONG,{'model_reported':'test-model','generation_seconds':0.1}))
    r=arena.compare(req(entrants=[dict(label='Model',kind='ollama',model='test-model'),dict(label='Bad',tests='def bad(:')],allow_local_model=True))
    assert r['entrants'][0]['status']=='review_required' and r['entrants'][0]['tests']==STRONG and not r['entrants'][0]['trials']
    assert r['entrants'][1]['status']=='invalid_tests' and r['ranked_count']==0
    def fail(*a):raise ValueError('offline')
    monkeypatch.setattr(arena,'ollama_generate',fail)
    r=arena.compare(req(entrants=[dict(label='Model',kind='ollama',model='test-model'),dict(label='Bad',tests='def bad(:')],allow_local_model=True))
    assert r['entrants'][0]['status']=='generation_failed'


def test_ollama_transport_mock():
    import io
    class Opener:
        def open(self,request,timeout):
            assert request.full_url=='http://127.0.0.1:11434/api/generate' and timeout==15
            payload=json.loads(request.data);assert payload['model']=='local:tag' and payload['options']['seed']==42 and not payload['stream']
            return io.BytesIO(json.dumps({'done':True,'response':'```python\n'+STRONG+'\n```','model':'local:tag','eval_count':100}).encode())
    with patch.object(arena.urllib.request,'build_opener',return_value=Opener()):
        code,meta=arena.ollama_generate('local:tag','prompt',42,15)
    assert code.strip()==STRONG.strip() and meta['output_tokens']==100
    with pytest.raises(ValueError):arena.NoRedirect().redirect_request(None,None,302,'',{},'https://example.org')


def test_repeated_outcomes_unranked(monkeypatch):
    # Deterministic simulation of an unstable suite to test the ranking policy.
    n=0
    def analyze(project,**kw):
        nonlocal n;n+=1
        m=arena.plan(project,'solution.py')[0][0];s='killed' if n%2 else 'survived'
        return {'status':'completed','results':[dict(id=m.id,status=s)],'counts':{s:1},'score':100 if s=='killed' else 0,'coverage':100,'duration':1}
    monkeypatch.setattr(arena,'analyze',analyze)
    r=arena.compare(req(trials=2,max_mutants=1));assert r['ranked_count']==0 and all(e['status']=='inconsistent' for e in r['entrants'])


def test_arena_api_and_assets(monkeypatch):
    client=TestClient(api.app,base_url='http://localhost');headers={'X-BluffCheck-Local':'1'}
    assert client.get('/assets/arena.js').status_code==200 and client.get('/assets/arena.css').status_code==200
    assert client.post('/api/v1/arena/jobs',json=req().model_dump()).status_code==403
    assert client.post('/api/v1/arena/jobs',json=req(trust_project=False).model_dump(),headers=headers).status_code==400
    monkeypatch.setattr(arena,'compare',lambda p,e,cb:{'status':'completed','source':p.source})
    response=client.post('/api/v1/arena/jobs',json=req().model_dump(),headers=headers);assert response.status_code==202
    ident=response.json()['id']
    for _ in range(30):
        job=client.get('/api/v1/labs/jobs/'+ident).json()
        if job['status']!='running':break
        time.sleep(.05)
    assert job['status']=='completed' and job['result']['source']==SOURCE


def test_real_arena_api_job():
    client=TestClient(api.app,base_url='http://localhost');headers={'X-BluffCheck-Local':'1'}
    res=client.post('/api/v1/arena/jobs',json=req(max_mutants=1).model_dump(),headers=headers)
    assert res.status_code==202;ident=res.json()['id'];deadline=time.monotonic()+60
    while time.monotonic()<deadline:
        job=client.get('/api/v1/labs/jobs/'+ident).json()
        if job['status']!='running': break
        time.sleep(.1)
    assert job['status']=='completed' and job['result']['selected_mutants']==1
    assert job['result']['ranked_count']==2 and all(t['matched_plan'] for e in job['result']['entrants'] for t in e['trials'])


def test_generated_suite_can_execute_only_with_opt_in(monkeypatch):
    monkeypatch.setattr(arena,'ollama_generate',lambda *a:(STRONG,{'model_reported':'fake-local','generation_seconds':0.01}))
    r=arena.compare(req(entrants=[dict(label='Model',kind='ollama',model='fake-local'),dict(label='Manual',tests=WEAK)],allow_local_model=True,execute_generated=True,max_mutants=1))
    assert r['entrants'][0]['status']=='complete' and r['entrants'][0]['trials'][0]['matched_plan']
