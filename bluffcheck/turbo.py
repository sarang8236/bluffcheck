"""Optional performance experiments, conservative local cache and evidence review."""
from __future__ import annotations
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import tempfile
from collections import defaultdict
from threading import Lock

CACHE_SCHEMA = 2
CACHE_LIMIT = 1000
CACHE_MAX_BYTES = 64 * 1024 * 1024
CACHE_ENTRY_LIMIT = 256 * 1024
NOTE = ('Turbo prioritizes tests with observed line coverage and stops on the first failure. '
        'Each priority group is checked on the original project before fresh mutation execution; order-dependent mutant behavior can still differ. Use a fresh standard run for release gates. '
        'Cache reuse assumes deterministic, self-contained tests and unchanged external dependencies.')


def stable_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()).hexdigest()


def snapshot_hash(root):
    """Hash all copied files, not just Python source: tests, data, configs, etc."""
    root = Path(root)
    h = hashlib.sha256()
    for p in sorted(root.rglob('*'), key=lambda p: p.relative_to(root).as_posix()):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix().encode('utf-8')
        h.update(len(rel).to_bytes(8, 'big')); h.update(rel)
        content = hashlib.sha256()
        with p.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                content.update(chunk)
        h.update(content.digest())
    return h.hexdigest()


def fingerprint(base, original, config, baseline):
    from . import engine
    env_keys = ('PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','LD_LIBRARY_PATH','VIRTUAL_ENV')
    versions = sorted((str(d.metadata.get('Name','')).lower(),str(d.version)) for d in importlib.metadata.distributions())
    files = [Path(engine.__file__), Path(__file__), Path(__file__).with_name('bc_turbo_plugin.py')]
    payload = {'schema':CACHE_SCHEMA,'snapshot':snapshot_hash(base),'root':str(original),'python':sys.version,'executable':sys.executable,
               'packages':versions,'env':{k:os.environ.get(k) for k in env_keys},'config':config,
               'engine':[hashlib.sha256(p.read_bytes()).hexdigest() for p in files],
               'baseline':baseline.get('tests')}
    return stable_hash(payload)


def default_cache():
    return Path(os.environ.get('BLUFFCHECK_TURBO_CACHE', str(Path.home()/'.bluffcheck'/'turbo-cache')))


class ResultCache:
    def __init__(self, directory, fingerprint):
        self.root = Path(directory); self.root.mkdir(parents=True, exist_ok=True)
        self.fingerprint = fingerprint; self.lock = Lock()
    def key(self, mutant, priority):
        return stable_hash([self.fingerprint, mutant, sorted(priority)])
    def read(self, key):
        try:
            p = self.root/(key+'.json')
            if p.stat().st_size > CACHE_ENTRY_LIMIT: return None
            item = json.loads(p.read_text(encoding='utf-8'))
            if item.get('key') != key or item.get('schema') != CACHE_SCHEMA: return None
            row = item['result']; result = row['execution']; tests = result['tests']
            if row['status'] not in {'killed','survived'} or result['state']!='completed' or not isinstance(tests,dict): return None
            if result['exit_code'] != (1 if row['status']=='killed' else 0): return None
            if any(type(tests.get(k)) is not int or tests[k]<0 for k in ('tests','failures','errors','skipped','passed')): return None
            if not isinstance(tests.get('case_outcomes'),dict) or not isinstance(tests.get('case_ids'),list) or not isinstance(tests.get('skipped_ids'),list): return None
            os.utime(p, None)
            return row
        except (OSError, ValueError, KeyError, TypeError, AttributeError): return None
    def write(self, key, row):
        if row.get('status') not in {'killed','survived'}: return
        # No source expressions, raw test output or absolute project paths in cache records.
        ex = dict(row['execution']); ex.pop('output',None)
        data = json.dumps({'key':key,'schema':CACHE_SCHEMA,'result':{'status':row['status'],'execution':ex,'prioritized_tests':row.get('prioritized_tests',0),'fallback':row.get('fallback',False),'priority_rejected':row.get('priority_rejected',False)}}, ensure_ascii=True)
        if len(data.encode())>CACHE_ENTRY_LIMIT: return
        try:
            with self.lock:
                with tempfile.NamedTemporaryFile(dir=self.root, suffix='.tmp', delete=False, mode='w', encoding='utf-8') as f:
                    p=Path(f.name); f.write(data)
                try: p.replace(self.root/(key+'.json'))
                finally: p.unlink(missing_ok=True)
        except OSError: pass
    def prune(self):
        # Bounded, best-effort LRU. Only manage cache-shaped filenames.
        try:
            files=[]
            for p in self.root.glob('*.json'):
                if len(p.stem)==64 and all(c in '0123456789abcdef' for c in p.stem):
                    try: s=p.stat(); files.append((s.st_mtime,s.st_size,p))
                    except OSError: pass
            total=sum(x[1] for x in files)
            count=len(files)
            for _,size,p in sorted(files):
                if count<=CACHE_LIMIT and total<=CACHE_MAX_BYTES: break
                try: p.unlink(); total-=size; count-=1
                except OSError: pass
        except OSError: pass


def redundancy(report):
    """Greedy set cover over complete observed test outcomes, not a deletion recommendation."""
    before = report.get('baseline',{}).get('tests') or {}
    expected = before.get('case_outcomes',{})
    if before.get('case_ids') is not None and len(before['case_ids'])!=len(expected): expected={}
    passing = {case for case,status in expected.items() if status=='passed'}
    sets = {case:set() for case in passing}; excluded=0; observed=set()
    for row in report.get('results',[]):
        if row.get('status') not in {'killed','survived'}: continue
        stats=row.get('execution',{}).get('tests') or {}; actual=stats.get('case_outcomes',{})
        if (not expected or (stats.get('case_ids') is not None and len(stats['case_ids'])!=len(actual)) or set(actual)!=set(expected) or any(actual[k] not in ('passed','failed') for k in passing)
            or any(actual[k]!=v for k,v in expected.items() if k not in passing) or row.get('cache_hit')
            or report.get('configuration',{}).get('turbo')):
            excluded+=1; continue
        observed.add(row['id'])
        for case in passing:
            if actual[case]=='failed': sets[case].add(row['id'])
    universe=set().union(*sets.values()) if sets else set(); remaining=set(universe); chosen=[]
    while remaining:
        best=min(sets,key=lambda case:(-len(sets[case]&remaining),case))
        if not sets[best]&remaining: break
        chosen.append(best); remaining-=sets[best]
    groups=defaultdict(list)
    for case,ids in sorted(sets.items()):
        if ids: groups[tuple(sorted(ids))].append(case)
    return {'observed_mutants':len(observed),'excluded_incomplete':excluded,'detected_mutants':len(universe),
            'baseline_passing_tests':len(passing),'selected_tests':chosen,
            'candidates':[case for case in sorted(passing-set(chosen)) if sets[case]],
            'no_observed_kills':[case for case in sorted(passing) if not sets[case]],
            'identical_detection_groups':[{'tests':v,'mutants':list(k)} for k,v in sorted(groups.items()) if len(v)>1],
            'matrix':[{'test':case,'kills':sorted(ids)} for case,ids in sorted(sets.items())],
            'note':'Greedy set cover preserves detection of observed mutants only. It is not necessarily a minimum set, and never proves that a test can be deleted. Full-suite failures with missing outcomes are excluded.'}


def equivalent_review(report):
    rows=[]
    for row in report.get('results',[]):
        if row.get('status')!='survived': continue
        identical=False
        try:
            identical=ast.dump(ast.parse(row['original'],mode='eval'),include_attributes=False)==ast.dump(ast.parse(row['replacement'],mode='eval'),include_attributes=False)
        except (SyntaxError,ValueError): pass
        rows.append({'id':row['id'],'file':row['file'],'line':row['line'],'operator':row['operator'],
                     'reason':'Identical expression AST; review context.' if identical else 'Survived existing tests; equivalence is unknown.',
                     'candidate':identical})
    return {'rows':rows,'note':'Only identical expression ASTs are flagged as candidates. Other survivors are unproven. No results are excluded or rescored.'}


def experiment(project,scope,timeout,max_mutants,cancel,progress):
    from .engine import analyze,snapshot
    trials=[]; classic=None
    with tempfile.TemporaryDirectory(prefix='bluffcheck-turbo-lab-') as d:
        base=Path(d)/'project'; snapshot(Path(project).expanduser().resolve(),base)
        cache=Path(d)/'cache'
        for i,(label,fast,reuse) in enumerate((('Standard',False,False),('Turbo · cold cache',True,True),('Turbo · warm cache',True,True))):
            if cancel.is_set(): break
            progress(stage=label,done=i,total=3)
            r=analyze(base,scope=scope,workers=2,timeout=timeout,max_mutants=max_mutants,cancel=cancel,turbo=fast,reuse_cache=reuse,cache_dir=cache)
            if i==0: classic=r
            signature=sorted((x['id'],x['status']) for x in r['results']); ref=sorted((x['id'],x['status']) for x in classic['results'])
            comparable=bool(r['status']==classic['status']=='completed' and signature and signature==ref and all(x[1] in {'killed','survived','not_covered'} for x in signature) and r['baseline']['tests']==classic['baseline']['tests'])
            trials.append({'label':label,'status':r['status'],'duration':r['duration'],'score':r['score'],'counts':r['counts'],'selected':r.get('selected',0),'omitted':r.get('omitted',0),
                           'comparable':comparable,'speedup':round(classic['duration']/r['duration'],2) if comparable and r['duration'] else None,'turbo':r.get('turbo',{}),
                           'differences':[{'id':k,'standard':dict(ref).get(k),'trial':dict(signature).get(k)} for k in sorted(set(dict(ref))|set(dict(signature))) if dict(ref).get(k)!=dict(signature).get(k)]})
    return {'trials':trials,'redundancy':redundancy(classic or {}),'equivalence':equivalent_review(classic or {}),'note':NOTE+' One trial per mode, same snapshot and worker count. Speedups only shown for matching fully resolved selected outcomes; omitted mutants remain omitted.'}
