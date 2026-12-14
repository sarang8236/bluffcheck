"""Execute all six authored examples. No AI provider needed; results are measured."""
import json
from pathlib import Path
from bluffcheck.arena import ArenaRequest,compare

def main():
    results=[]
    for path in sorted(Path('examples/arena').glob('*.json')):
        d=json.loads(path.read_text(encoding='utf-8'));d['trust_project']=True
        r=compare(ArenaRequest(**d))
        results.append({'example':path.name,'selected_mutants':r['selected_mutants'],'omitted':r['omitted'],'entrants':[{'label':e['label'],'status':e['status'],'score':e.get('mean_score'),'coverage':e.get('mean_coverage'),'trials':e['trials']} for e in r['entrants']]})
        print(path.name,[(e['label'],e['status'],e.get('mean_score')) for e in r['entrants']],flush=True)
    Path('docs/measured/arena-examples.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__':main()
