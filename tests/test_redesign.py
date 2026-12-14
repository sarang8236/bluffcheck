"""Regression checks for the 1.0.1 redesign audit."""
import hashlib
import json
from pathlib import Path
import uuid
import pytest
from fastapi.testclient import TestClient
from bluffcheck import api, __version__
from bluffcheck.reports import store

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(api.app, base_url='http://localhost')


def test_local_docs_and_static_assets():
    assert client.get('/docs').status_code == 404
    assert client.get('/redoc').status_code == 404
    assert client.get('/openapi.json').json()['info']['version'] == __version__
    index = client.get('/').text
    assert index.index('/assets/refinement.css') > index.index('/assets/arena.css')
    assert client.get('/assets/refinement.css').status_code == 200
    assert 'font-family: "Inter"' in client.get('/assets/style.css').text
    assert client.get('/assets/anybody.woff2').content[:4] == b'wOF2'


@pytest.mark.parametrize('headers', [
    [('Host','localhost'),('Host','example.com')],
    [('Origin','http://localhost'),('Origin','https://example.com')],
    [('X-BluffCheck-Local','1'),('X-BluffCheck-Local','0')],
])
def test_ambiguous_headers_rejected(headers):
    assert client.post('/api/v1/projects/inspect', headers=headers, json={'project':'.'}).status_code == 403


@pytest.mark.parametrize('bad', [{'project':None}, {'score':'<img src=x>'}, {'score':float('nan')}, {'coverage':101}, {'results':[None]}, {'counts':{'killed':'a'}}])
def test_malformed_report_excluded(tmp_path, monkeypatch, bad):
    monkeypatch.setattr(api,'HISTORY',tmp_path)
    monkeypatch.setattr(api,'JOBS',{})
    ident=str(uuid.uuid4())
    r={'id':ident,'project':'demo','status':'completed','results':[],'counts':{},'score':None,'coverage':None,**bad}
    (tmp_path/f'{ident}.json').write_text(json.dumps(r), encoding='utf-8')
    assert client.get('/api/v1/analyses').json() == []
    assert client.get(f'/api/v1/analyses/{ident}').status_code == 409


def test_nonfinite_report_does_not_leave_temp_file(tmp_path):
    with pytest.raises(ValueError): store({'score':float('nan')},tmp_path)
    assert list(tmp_path.iterdir()) == []
