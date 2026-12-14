"""Run deterministic release examples against the real engine; no external services."""
import json
from pathlib import Path
from bluffcheck.engine import analyze
from bluffcheck import labs, turbo, arena
from bluffcheck.git_integration import gate
from threading import Event
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
EX=ROOT/'examples'/'release'
def main():
    evidence={}
    for name in ('warehouse','duplicate_detection','identity_drift','fixture_error','no_mutations','unicode_boundary','broken_baseline'):
        r=analyze(EX/name,workers=2,timeout=30)
        evidence[name]={k:r.get(k) for k in ('status','score','coverage','counts','selected','omitted')}
        if name=='warehouse':
            assert r['status']=='completed' and r['counts'].get('survived',0)>0
            assert labs.xray(EX/name)['edges']==[{'source':'orders.py','target':'stock.py'}]
            assert labs.intelligence(r)['recommendations']
        elif name=='duplicate_detection':
            assert r['score']==100 and turbo.redundancy(r)['identical_detection_groups']
        elif name in ('identity_drift','fixture_error'):
            assert r['counts'].get('execution_error',0)>0 and not gate(r,0)['passed']
        elif name=='no_mutations': assert r['score'] is None and not gate(r,0)['passed']
        elif name=='broken_baseline': assert r['status']=='baseline_failed' and r['score'] is None
        elif name=='unicode_boundary': assert r['status']=='completed' and r['counts'].get('killed',0)>0
        print(name,evidence[name],flush=True)
    for filename in ('07_shipping.json','08_sign.json'):
        data=json.loads((ROOT/'examples'/'arena'/filename).read_text());data['trust_project']=True
        result=arena.compare(arena.ArenaRequest(**data),Event())
        assert result['status']=='completed' and result['ranked_count']==2
        scores={e['label']:e['mean_score'] for e in result['entrants']}
        assert scores['Boundary suite']>scores['Basic suite']
        evidence[filename]=scores
        print(filename,scores,flush=True)
    print('All nine deterministic release scenarios passed.',flush=True)
    (ROOT/'docs'/'measured'/'v100-examples.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
