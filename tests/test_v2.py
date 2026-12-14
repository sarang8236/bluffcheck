from pathlib import Path
from threading import Event
import pytest
from bluffcheck.engine import plan, analyze, classify_execution, execute
from bluffcheck import api
from fastapi.testclient import TestClient


def test_modern_python_syntax(tmp_path):
    text = '''def f(x):
    """Leave this alone."""
    n: int = 2
    match x:
        case 3:
            return f"value {n + 1}"
        case _:
            return n
'''
    (tmp_path/'m.py').write_text(text,encoding='utf-8')
    muts, warnings = plan(tmp_path)
    assert not warnings
    assert any(m.original=='n + 1' for m in muts)
    assert any(m.original=='2' for m in muts)
    assert not any(m.original in {'3','int','"""Leave this alone."""'} for m in muts)
    for m in muts:
        compile(text[:m.start]+m.replacement+text[m.end:],'m.py','exec')


def test_unicode_line_separator(tmp_path):
    text='x = "a\u2028b"\ndef f():\n    return 1 + 2\n'
    (tmp_path/'m.py').write_text(text,encoding='utf-8')
    muts,_=plan(str(tmp_path))
    assert any(m.original=='1 + 2' for m in muts)
    for m in muts: compile(text[:m.start]+m.replacement+text[m.end:],'m.py','exec')


def test_skip_only_baseline(tmp_path):
    (tmp_path/'m.py').write_text('def f(): return 1')
    (tmp_path/'test_m.py').write_text('import pytest\n@pytest.mark.skip\ndef test_f(): pass\n')
    r=analyze(tmp_path)
    assert r['status']=='baseline_failed' and r['score'] is None


def test_mutation_induced_skip_and_fixture_error(tmp_path):
    (tmp_path/'m.py').write_text('def enabled(): return True\n')
    (tmp_path/'test_m.py').write_text('import pytest\nfrom m import enabled\n@pytest.fixture\ndef setup():\n    if not enabled(): pytest.skip("disabled")\ndef test_f(setup): assert enabled()\n')
    r=analyze(tmp_path,operators=['boolean'])
    assert r['counts']=={'execution_error':1} and r['score'] is None


def test_timeout(tmp_path):
    (tmp_path/'test_m.py').write_text('import time\ndef test_slow(): time.sleep(10)\n')
    assert execute(tmp_path,1,Event())['state']=='timed_out'


@pytest.mark.parametrize('code,fail,errors,passed,expected',[(1,1,0,0,'killed'),(1,0,1,0,'execution_error'),(0,0,0,1,'survived'),(0,0,0,0,'execution_error'),(2,0,1,0,'execution_error')])
def test_classification(code,fail,errors,passed,expected):
    base={'tests':{'tests':1,'failures':0,'errors':0,'passed':1,'skipped':0}}
    r={'state':'completed','exit_code':code,'tests':{'tests':1,'failures':fail,'errors':errors,'passed':passed,'skipped':int(not(passed or fail or errors))}}
    assert classify_execution(r,base)==expected


def test_v2_assets_and_export(tmp_path,monkeypatch):
    from bluffcheck.reports import store
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    r={'project':'sample','status':'completed','score':None,'coverage':None,'eligible':0,'counts':{},'results':[]}
    store(r,tmp_path)
    c=TestClient(api.app,base_url='http://localhost')
    assert c.get('/assets/brand-mark.png').headers['content-type']=='image/png'
    assert c.get('/api/v1/active').status_code==200
    for fmt in ('json','csv','html'):
        res=c.get(f"/api/v1/analyses/{r['id']}/export?format={fmt}")
        assert res.status_code==200 and res.content and 'attachment' in res.headers['content-disposition']
    assert c.get(f"/api/v1/analyses/{r['id']}/export?format=exe").status_code==400


def test_changed_test_identity_not_survived():
    base={'tests':{'tests':1,'failures':0,'errors':0,'passed':1,'skipped':0,'case_ids':['test_a'],'skipped_ids':[]}}
    r={'state':'completed','exit_code':0,'tests':dict(base['tests'],case_ids=['test_b'])}
    assert classify_execution(r,base)=='execution_error'


def test_mutated_fixture_error_not_killed(tmp_path):
    (tmp_path/'m.py').write_text('def enabled(): return True\n')
    (tmp_path/'test_m.py').write_text('import pytest\nfrom m import enabled\n@pytest.fixture\ndef setup():\n    if not enabled(): raise RuntimeError("bad setup")\ndef test_f(setup): assert enabled()\n')
    r=analyze(tmp_path,operators=['boolean'])
    assert r['counts']=={'execution_error':1}


def test_discovery_prunes_generated_and_test_folders(tmp_path):
    from bluffcheck.engine import discover
    for d in ['src','node_modules','tests','.hidden','build']:
        path=tmp_path/d; path.mkdir(); (path/'m.py').write_text('x = 1')
    assert [p.relative_to(tmp_path).as_posix() for p in discover(tmp_path)]==['src/m.py']


def test_snapshot_skips_external_symlink(tmp_path):
    from bluffcheck.engine import snapshot
    root=tmp_path/'root'; root.mkdir(); secret=tmp_path/'outside'; secret.write_text('outside')
    try: (root/'link').symlink_to(secret)
    except OSError: pytest.skip('Symlink unavailable')
    (root/'m.py').write_text('x=1'); dest=tmp_path/'copy'; snapshot(root,dest)
    assert (dest/'m.py').is_file() and not (dest/'link').exists()
