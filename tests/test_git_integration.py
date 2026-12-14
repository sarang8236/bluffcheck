import subprocess, sys, json, shutil, time
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from bluffcheck import api
from bluffcheck.git_integration import repository, github_slug, gate, summary, workflow
from bluffcheck.engine import analyze

@pytest.fixture
def repo(tmp_path):
    if not shutil.which('git'): pytest.skip('Git not installed')
    def git(*args): return subprocess.check_output(['git','-C',str(tmp_path),*args], text=True).strip()
    git('init','-b','main');git('config','user.email','test@example.invalid');git('config','user.name','Test')
    (tmp_path/'a.py').write_text('def f(x):\n    return x + 1\n')
    (tmp_path/'b.py').write_text('def g(x):\n    return x - 1\n')
    (tmp_path/'test_a.py').write_text('from a import f\ndef test_f(): assert f(2)==4\n')
    git('add','.');git('commit','-m','base');git('branch','base');git('remote','add','origin','https://secret-token@github.com/example/project.git')
    (tmp_path/'a.py').write_text('def f(x):\n    return x + 2\n')
    return tmp_path

def test_remote_redaction(repo):
    r=repository(repo,'base'); assert r['github']=='example/project' and r['files']==['a.py'] and r['dirty']
    assert 'secret-token' not in json.dumps(r)
    assert github_slug('git@github.com:example/project.git')=='example/project'
    assert github_slug('https://github.com.evil.com/example/project') is None
    assert github_slug('https://github.com/example/project?token=secret') is None

def test_untracked_and_scope(repo):
    (repo/'new module.py').write_text('x=1\n');(repo/'test_new.py').write_text('x=2\n');(repo/'b.py').unlink()
    assert repository(repo,'base')['files']==['a.py','new module.py']
    assert repository(repo,'base','a.py')['files']==['a.py']
    with pytest.raises(ValueError): repository(repo,'--help')
    with pytest.raises(ValueError): repository(repo,'base','..')

def test_changed_file_real_execution(repo):
    r=analyze(repo,source_files=repository(repo,'base')['files'],workers=2,timeout=30)
    assert r['status']=='completed' and r['results'] and {x['file'] for x in r['results']}=={'a.py'}
    assert r['score']==100 and r['coverage']==100 and gate(r,70)['passed']
    assert 'a.py' not in summary(r,70)

def test_gate_conservative():
    r={'status':'completed','score':100,'eligible':1,'counts':{'killed':1},'omitted':0}
    assert gate(r,100)['passed']
    for change in [{'omitted':1},{'counts':{'killed':1,'timed_out':1}},{'score':None},{'score':60},{'planning_warnings':1},{'status':'cancelled'}]:
        assert not gate({**r,**change},70)['passed']

def test_workflow_validation():
    y=workflow('example/bluffcheck','a'*40,80,50,'requirements');assert 'pull_request:' in y and 'pull_request_target' not in y and 'persist-credentials: false' in y and '--min-score 80' in y
    assert '${{ github.event.pull_request.base.sha }}' in y and '${args[@]}' in y
    with pytest.raises(ValueError): workflow('example/evil\nrun: hack','a'*40)
    with pytest.raises(ValueError): workflow('example/repo','main')

def test_api_inspect_and_run(repo,monkeypatch,tmp_path):
    client=TestClient(api.app,base_url='http://localhost'); h={'X-BluffCheck-Local':'1'}
    body={'project':str(repo),'base':'base','trust_project':True}
    assert client.post('/api/v1/git/inspect',json=body).status_code==403
    assert client.post('/api/v1/git/inspect',headers=h,json={**body,'trust_project':False}).status_code==400
    assert client.post('/api/v1/git/inspect',headers=h,json=body).json()['files']==['a.py']
    assert client.post('/api/v1/git/workflow',headers=h,json={'slug':'example/repo','commit':'a'*40}).status_code==200
    assert client.get('/assets/git.js').status_code==200
    monkeypatch.setattr(api,'HISTORY',tmp_path/'reports')
    res=client.post('/api/v1/analyses',headers=h,json={'project':str(repo),'trust_project':True,'changed_from':'base','min_score':70});assert res.status_code==202
    for i in range(400):
        j=client.get('/api/v1/analyses/'+res.json()['id']).json()
        if j['status']!='running':break
        time.sleep(.1)
    assert j['status']=='completed' and j['report']['quality_gate']['passed'] and j['report']['git']['files']==['a.py']

def test_cli_exit_and_summary(repo,tmp_path):
    output=tmp_path/'summary.md'
    p=subprocess.run([sys.executable,'-m','bluffcheck.cli','run',str(repo),'--trust-project','--changed-from','base','--min-score','70','--max-mutants','1','--summary',str(output),'--output',str(tmp_path/'reports')],capture_output=True,text=True,timeout=60)
    assert p.returncode==3 and 'FAIL' in output.read_text() and 'omitted' in output.read_text().lower()


def test_github_pr_listing_mock(monkeypatch):
    from bluffcheck import git_integration as gi
    def fake(args,**kw):
        assert args[:3]==['gh','pr','list'] and 'github.com/example/project' in args
        return subprocess.CompletedProcess(args,0,json.dumps([{'number':7,'title':'test','headRefName':'feature','baseRefName':'main','isDraft':False}]).encode(),b'')
    monkeypatch.setattr(gi.subprocess,'run',fake)
    client=TestClient(api.app,base_url='http://localhost');h={'X-BluffCheck-Local':'1'}
    assert client.post('/api/v1/git/pulls',headers=h,json={'slug':'example/project'}).status_code==400
    r=client.post('/api/v1/git/pulls',headers=h,json={'slug':'example/project','allow_network':True})
    assert r.status_code==200 and r.json()['pulls'][0]['url']=='https://github.com/example/project/pull/7'
