import ast
from pathlib import Path
from threading import Event
import pytest
from bluffcheck.engine import analyze, plan, summarize, alternatives
from bluffcheck.reports import export

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('expression,kind',[('a + b','arithmetic'),('a >= b','comparison'),('a and b','boolean'),('True','boolean'),('42','constant'),("'hello'",'constant')])
def test_operators(expression,kind):
    options=list(alternatives(ast.parse(expression,mode='eval').body)); assert options and all(o[0]==kind for o in options)
    for _,node in options: ast.parse(ast.unparse(node),mode='eval')

def test_control_and_return():
    assert next(alternatives(ast.parse('if x: pass').body[0]))[0]=='condition'
    assert next(alternatives(ast.parse('def f(): return x').body[0].body[0]))[0]=='return'

def test_plan_deterministic_and_unicode(tmp_path):
    (tmp_path/'m.py').write_text('def f(é):\n    return é + 1\n',encoding='utf-8')
    (tmp_path/'test_m.py').write_text('assert 1 == 1')
    a,w=plan(tmp_path); b,_=plan(tmp_path); assert a==b and not w and all(x.file=='m.py' for x in a)
    source=(tmp_path/'m.py').read_text(encoding='utf-8'); assert any(x.original=='é + 1' for x in a)
    for m in a: compile(source[:m.start]+m.replacement+source[m.end:],'m.py','exec')

def test_scope_escape(tmp_path):
    with pytest.raises(ValueError): plan(tmp_path,'..')

def test_score_policy():
    r=summarize([{'status':s} for s in ['killed','survived','not_covered','timed_out','invalid']]); assert r['eligible']==3 and r['score']==33.33
    assert summarize([{'status':'invalid'}])['score'] is None

@pytest.mark.parametrize('project,expected',[('weak',33.33),('strong',100.0)])
def test_real_example(project,expected,tmp_path):
    path=ROOT/'examples'/project; original=(path/'calculator.py').read_bytes()
    r=analyze(path,workers=3,timeout=20); assert r['status']=='completed'; assert r['score']==expected and r['coverage']==100
    assert (path/'calculator.py').read_bytes()==original
    for fmt in ['json','csv','html']: assert export(r,tmp_path/f'report.{fmt}',fmt).stat().st_size>0

def test_baseline_failure(tmp_path):
    (tmp_path/'m.py').write_text('def f(): return 1\n'); (tmp_path/'test_m.py').write_text('def test_fail(): assert False\n')
    r=analyze(tmp_path); assert r['status']=='baseline_failed' and r['score'] is None and not r['results']

def test_cancelled(tmp_path):
    (tmp_path/'test_m.py').write_text('def test_a(): assert True\n'); event=Event(); event.set()
    r=analyze(tmp_path,cancel=event); assert r['status']=='cancelled' and r['score'] is None

def test_uncovered(tmp_path):
    (tmp_path/'m.py').write_text('def f(): return 1\ndef g():\n    return 2\n'); (tmp_path/'test_m.py').write_text('from m import f\ndef test_f(): assert f()==1\n')
    r=analyze(tmp_path,workers=3); assert r['counts']['not_covered']>=1

def test_max_mutants(tmp_path):
    (tmp_path/'m.py').write_text('def f(): return 1+2\n'); (tmp_path/'test_m.py').write_text('from m import f\ndef test_f(): assert f()==3\n')
    r=analyze(tmp_path,max_mutants=1); assert r['selected']==1 and r['omitted']>0
