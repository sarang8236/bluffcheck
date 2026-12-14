import hashlib, importlib.util, json
from pathlib import Path
import pytest
spec=importlib.util.spec_from_file_location('upgrade',Path(__file__).resolve().parents[1]/'scripts'/'upgrade.py');up=importlib.util.module_from_spec(spec);spec.loader.exec_module(up)

def fixture(tmp_path):
    src=tmp_path/'new';target=tmp_path/'old';src.mkdir();target.mkdir()
    for root in (src,target):
        (root/'bluffcheck').mkdir();(root/'pyproject.toml').write_text('new' if root==src else 'old');(root/'bluffcheck'/'engine.py').write_text('engine')
    (src/'extra.txt').write_text('added');(target/'.venv').mkdir();(target/'.venv'/'marker').write_text('installed');(target/'.git').mkdir();(target/'.git'/'marker').write_text('history')
    (src/'RELEASE_MANIFEST.json').write_text(json.dumps({'files':{x:up.digest(src/x) for x in ['pyproject.toml','bluffcheck/engine.py','extra.txt']}}))
    return src,target

def test_upgrade_and_rollback(tmp_path):
    src,target=fixture(tmp_path);backup=up.apply(src,target);assert (target/'pyproject.toml').read_text()=='new';assert (target/'.venv/marker').read_text()=='installed';assert (target/'.git/marker').read_text()=='history';assert (target/'extra.txt').exists();assert (target/'RELEASE_MANIFEST.json').read_bytes()==(src/'RELEASE_MANIFEST.json').read_bytes()
    up.rollback(backup);assert (target/'pyproject.toml').read_text()=='old' and not (target/'extra.txt').exists() and not (target/'RELEASE_MANIFEST.json').exists()

def test_modified_source_and_rollback_refused(tmp_path):
    src,target=fixture(tmp_path);(src/'extra.txt').write_text('tampered');
    with pytest.raises(ValueError):up.apply(src,target)
    (src/'extra.txt').write_text('added');backup=up.apply(src,target);(target/'extra.txt').write_text('user change')
    with pytest.raises(ValueError):up.rollback(backup)
    assert (target/'extra.txt').read_text()=='user change'

def test_reject_sensitive_paths(tmp_path):
    for p in ['../oops','.venv/marker','.git/config','.env','/etc/passwd','C:/x']:
        with pytest.raises(ValueError):up.path_under(tmp_path,p)
