"""Exercise path aliases and Git line ending conversion on every CI platform."""
import subprocess
import tempfile
from pathlib import Path
import shutil
import pytest
from bluffcheck import engine, repair, git_integration


def test_aliased_temp_coverage_and_repair(tmp_path, monkeypatch):
    project = tmp_path / 'project'
    project.mkdir()
    (project / 'eligibility.py').write_text('def eligible(age: int):\n    return age >= 18\n', encoding='utf-8')
    (project / 'test_eligibility.py').write_text('from eligibility import eligible\ndef test_adult(): assert eligible(21) is True\n', encoding='utf-8')
    original = tempfile.TemporaryDirectory

    class AliasedDirectory(original):
        def __enter__(self):
            path = Path(super().__enter__())
            if path.name.startswith(('bluffcheck-', 'bluffcheck-repair-')) and not path.name.startswith('bluffcheck-junit-'):
                # A lexical alias emulates a Windows short/long path mismatch.
                alias = path / 'alias'
                alias.mkdir()
                return str(alias / '..')
            return str(path)

    monkeypatch.setattr(tempfile, 'TemporaryDirectory', AliasedDirectory)
    report = engine.analyze(project, workers=2, timeout=30, turbo=True)
    assert report['coverage'] == 100, report['warnings']
    assert report['turbo']['mapped_lines'] > 0
    survivor = next(r for r in report['results'] if r['operator']=='comparison' and r['status']=='survived')
    result = repair.repair(project, report, survivor['id'], timeout=30)
    assert result['verified'], result


def test_git_crlf_checkout(tmp_path):
    if not shutil.which('git'):
        pytest.skip('Git not installed')
    def git(*args):
        return subprocess.check_output(['git','-C',str(tmp_path),*args], stderr=subprocess.STDOUT)
    git('init','-b','main')
    git('config','user.name','Test')
    git('config','user.email','test@example.invalid')
    git('config','core.autocrlf','true')
    for name in ('a.py','b.py'):
        (tmp_path/name).write_bytes(b'def f(x):\r\n    return x + 1\r\n')
    git('add','.')
    git('commit','-m','base')
    (tmp_path/'a.py').write_bytes(b'def f(x):\r\n    return x + 2\r\n')
    assert git_integration.repository(tmp_path,'HEAD')['files'] == ['a.py']


def test_git_inspection_keeps_system_config(monkeypatch, tmp_path):
    monkeypatch.setenv('GIT_CONFIG_NOSYSTEM','1')
    def fake(args, **kwargs):
        assert 'GIT_CONFIG_NOSYSTEM' not in kwargs['env']
        assert kwargs['env']['GIT_OPTIONAL_LOCKS'] == '0'
        return subprocess.CompletedProcess(args, 0, b'ok', b'')
    monkeypatch.setattr(git_integration.subprocess,'run',fake)
    assert git_integration.git(tmp_path,'status') == 'ok'
