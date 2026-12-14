"""Reproduce the six trusted bundled example reports and one controlled experiment."""
import argparse
import json
import sys
from pathlib import Path
from threading import Event
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from bluffcheck.engine import analyze
from bluffcheck.turbo import experiment,redundancy

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',default='turbo-example-results.json');args=parser.parse_args()
    out={'examples':[]}
    for project in sorted((ROOT/'examples'/'turbo').iterdir()):
        if not project.is_dir():continue
        r=analyze(project,workers=2,timeout=30)
        d=redundancy(r)
        row={'project':project.name,'status':r['status'],'score':r['score'],'coverage':r['coverage'],'counts':r['counts'],'selected':r.get('selected',0),'duplicate_groups':len(d['identical_detection_groups']),'review_candidates':len(d['candidates'])}
        out['examples'].append(row);print(json.dumps(row),flush=True)
    out['shipping_experiment']=experiment(ROOT/'examples'/'turbo'/'shipping','.',30,5,Event(),lambda **kw:None)
    Path(args.output).write_text(json.dumps(out,indent=2),encoding='utf-8');print('Wrote',args.output,flush=True)
if __name__=='__main__':main()
