from pathlib import Path
from threading import Event
import json
import time
import pytest
from fastapi.testclient import TestClient
from bluffcheck import api, turbo
from bluffcheck.engine import analyze
from bluffcheck.git_integration import gate

ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'examples'/'turbo'


def simple(root):
    (root/'m.py').write_text('def f(x): return x + 1\n')
    (root/'test_m.py').write_text('from m import f\ndef test_a(): assert f(3)==4\n')


def test_cache_and_snapshot_invalidation(tmp_path):
    root=tmp_path/'project'; root.mkdir(); simple(root); cache=tmp_path/'cache'
    def run(): return analyze(root,turbo=True,reuse_cache=True,cache_dir=cache,operators=['arithmetic'],workers=1,timeout=30)
    cold=run(); warm=run()
    assert cold['score']==warm['score']==100
    assert cold['turbo']['mapped_lines']>0 and cold['turbo']['priority_checks']==1
    assert cold['turbo']['cache_hits']==0 and warm['turbo']['cache_hits']==1 and warm['turbo']['executed_mutants']==0
    assert warm['baseline']['tests']['passed']==1
    assert 'output' not in warm['results'][0]['execution']
    (root/'data.txt').write_text('data change')
    assert run()['turbo']['cache_hits']==0
    (root/'test_m.py').write_text('from m import f\ndef test_a(): assert f(3)==4\n# changed test\n')
    assert run()['turbo']['cache_hits']==0


def test_cache_corruption_and_unresolved(tmp_path):
    c=turbo.ResultCache(tmp_path,'fingerprint');key=c.key({'id':'abc'},[])
    (tmp_path/(key+'.json')).write_text('{bad json')
    assert c.read(key) is None
    c.write(key,{'status':'timed_out'});assert c.read(key) is None
    (tmp_path/(key+'.json')).write_text(json.dumps({'key':key,'schema':turbo.CACHE_SCHEMA,'result':{'status':'killed','execution':{'state':'completed','exit_code':1,'tests':{}}}}))
    assert c.read(key) is None
    assert c.key({'id':'abc'},['test_a'])!=key


def test_snapshot_hash_includes_data(tmp_path):
    (tmp_path/'a.txt').write_text('a');a=turbo.snapshot_hash(tmp_path)
    (tmp_path/'a.txt').write_text('b');assert turbo.snapshot_hash(tmp_path)!=a
    (tmp_path/'a.txt').write_text('a');assert turbo.snapshot_hash(tmp_path)==a
    (tmp_path/'a.txt').rename(tmp_path/'b.txt');assert turbo.snapshot_hash(tmp_path)!=a


def test_standard_redundancy_and_gate():
    r=analyze(EX/'billing',workers=2,timeout=30,operators=['arithmetic'])
    review=turbo.redundancy(r)
    assert r['score']==100 and review['detected_mutants']==2 and review['observed_mutants']==2
    assert len(review['selected_tests'])==2 and len(review['candidates'])==1
    assert len(review['identical_detection_groups'])==1
    assert gate(r,100)['passed']
    r['configuration']['turbo']=True
    assert not gate(r,0)['passed'] and turbo.redundancy(r)['observed_mutants']==0


def test_priority_order_safety():
    r=analyze(EX/'order_sensitive',workers=2,timeout=30,turbo=True,operators=['constant'])
    assert r['status']=='completed' and r['turbo']['rejected_priorities']>=1
    # Numeric changes 5 -> 4 and 6 both survive; standard fallback must preserve that.
    numeric=[x for x in r['results'] if x['original']=='5']
    assert len(numeric)==2 and all(x['status']=='survived' and x['priority_rejected'] for x in numeric)


def test_equivalence_no_score_change():
    r={'score':0,'results':[{'id':'x','file':'m.py','line':1,'operator':'arithmetic','status':'survived','original':'a + b','replacement':'(a+b)'},{'id':'y','file':'m.py','line':2,'operator':'comparison','status':'survived','original':'x >= 1','replacement':'x > 1'}]}
    q=turbo.equivalent_review(r)
    assert [x['candidate'] for x in q['rows']]==[True,False] and r['score']==0


def test_incomplete_matrix_excluded():
    r={'baseline':{'tests':{'case_outcomes':{'a':'passed','b':'passed'}}},'results':[{'id':'m','status':'killed','execution':{'tests':{'case_outcomes':{'a':'failed'}}}}]}
    d=turbo.redundancy(r); assert d['observed_mutants']==0 and d['excluded_incomplete']==1 and not d['selected_tests']


def test_turbo_api_validation():
    c=TestClient(api.app,base_url='http://localhost'); h={'X-BluffCheck-Local':'1'}
    assert c.post('/api/v1/analyses',headers=h,json={'project':str(EX/'billing'),'trust_project':True,'reuse_cache':True}).status_code==400
    assert c.post('/api/v1/analyses',headers=h,json={'project':str(EX/'billing'),'trust_project':True,'turbo':True,'min_score':70}).status_code==400
    assert c.post('/api/v1/labs/jobs',headers=h,json={'kind':'turbo','project':str(EX/'billing')}).status_code==400
    assert c.get('/assets/turbo.js').status_code==200


def test_experiment_and_api(tmp_path,monkeypatch):
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    c=TestClient(api.app,base_url='http://localhost'); h={'X-BluffCheck-Local':'1'}
    response=c.post('/api/v1/labs/jobs',headers=h,json={'kind':'turbo','project':str(EX/'billing'),'trust_project':True,'max_mutants':1,'timeout':30})
    assert response.status_code==202;ident=response.json()['id'];deadline=time.monotonic()+120
    while time.monotonic()<deadline:
        j=c.get('/api/v1/labs/jobs/'+ident).json()
        if j['status']!='running': break
        time.sleep(.2)
    assert j['status']=='completed',j
    rows=j['result']['trials'];assert len(rows)==3 and all(x['comparable'] for x in rows)
    assert rows[2]['turbo']['cache_hits']==1 and rows[2]['turbo']['executed_mutants']==0
    assert j['result']['redundancy']['observed_mutants']==1
