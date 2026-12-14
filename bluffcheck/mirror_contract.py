"""Focused self-test contract, copied into Mirror's temporary project."""
import ast
from bluffcheck.engine import alternatives, summarize, plan, classify_execution, is_test
from pathlib import Path


def test_detection_score():
    r=summarize([{'status':'killed'},{'status':'survived'},{'status':'not_covered'},{'status':'timed_out'}])
    assert r['eligible']==3 and r['score']==33.33
    assert summarize([])['score'] is None


def test_operators():
    assert ast.unparse(next(alternatives(ast.parse('a+b',mode='eval').body))[1])=='a - b'
    assert ast.unparse(next(alternatives(ast.parse('a>=b',mode='eval').body))[1])=='a > b'
    assert list(alternatives(ast.parse('True',mode='eval').body))[0][1].value is False


def test_test_detection():
    assert is_test(Path('tests/a.py')) and is_test(Path('test_a.py'))
    assert not is_test(Path('src/main.py'))


def test_classification():
    stats={'tests':1,'failures':0,'errors':0,'skipped':0,'passed':1}
    base={'tests':stats}; assert classify_execution({'state':'completed','exit_code':0,'tests':stats},base)=='survived'
    assert classify_execution({'state':'timed_out'},base)=='timed_out'
    assert classify_execution({'state':'completed','exit_code':1,'tests':dict(stats,failures=1,passed=0)},base)=='killed'


def test_plan(tmp_path):
    (tmp_path/'app.py').write_text('def f(a,b):\n    return a+b\n')
    mutants,warnings=plan(tmp_path); assert not warnings and any(m.operator=='arithmetic' and m.original=='a+b' for m in mutants)
