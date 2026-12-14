"""Bounded differential input search and execution-verified, additive pytest repairs.
Trusted local code only. Observed original behavior is not a specification.
"""
from __future__ import annotations
import ast
import difflib
import hashlib
import itertools
import json
import math
import random
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Event
from .engine import snapshot, read_source, plan, execute, _execute

# A separate interpreter imports the exact snapshot module. It never executes in the API process.
PROBE = r'''
import importlib, json, math, pathlib, sys
root=pathlib.Path.cwd(); req=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
# -c starts with the project directory; src layout is also supported.
sys.path[:0]=[str(root/'src'),str(root)]
module=importlib.import_module(req['module'])
if pathlib.Path(module.__file__).resolve() != (root/req['file']).resolve():
    raise RuntimeError('Imported module is not the requested snapshot file')
fn=getattr(module,req['function']); results=[]
for args in req['inputs']:
    try:
        value=fn(*args)
        if type(value) in (bool,int,float,str,type(None)) and (type(value)!=float or math.isfinite(value)) and (type(value)!=int or value.bit_length()<=256) and (type(value)!=str or len(value)<=2000):
            results.append({'type':type(value).__name__,'value':value})
        else: results.append(None)
    except Exception: results.append(None)
pathlib.Path(sys.argv[2]).write_text(json.dumps(results,allow_nan=False),encoding='utf-8')
'''

def _target(root, report, mutant_id):
    rows=[r for r in report.get('results',[]) if r.get('id')==mutant_id]
    if report.get('status')!='completed' or len(rows)!=1 or rows[0].get('status')!='survived':
        raise ValueError('Select a surviving mutant from a completed analysis.')
    root=Path(root).resolve()
    row=rows[0]; file=row['file']; p=root/file
    if not p.resolve().is_relative_to(root) or not p.is_file(): raise ValueError('Source file missing from current project.')
    source,encoding=read_source(p)
    if report.get('source_snapshots',{}).get(file)!=source:
        raise ValueError('Source snapshot missing or source changed. Run a fresh analysis first.')
    # Rebuild the mutation rather than trusting arbitrary replacement strings from a report.
    mutants,_=plan(root,file)
    found=next((m for m in mutants if m.id==mutant_id),None)
    if not found or any(getattr(found,k)!=row.get(k) for k in ('start','end','replacement','original','file','function')):
        raise ValueError('Mutation evidence no longer matches the current engine. Run a fresh analysis.')
    tree=ast.parse(source)
    funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==found.function and n.lineno<=found.line<=n.end_lineno]
    if len(funcs)!=1 or funcs[0].decorator_list or any(isinstance(n,(ast.Yield,ast.YieldFrom)) for n in ast.walk(funcs[0])):
        raise ValueError('This release supports undecorated top-level synchronous functions, not methods, generators or nested functions.')
    fn=funcs[0]; a=fn.args; args=a.posonlyargs+a.args
    if not 1<=len(args)<=4 or a.vararg or a.kwarg or a.kwonlyargs:
        raise ValueError('Supported functions take 1–4 positional parameters, without variadic or keyword-only parameters.')
    parts=Path(file).with_suffix('').parts
    if parts[0]=='src': parts=parts[1:]
    if parts[-1]=='__init__': parts=parts[:-1]
    if not parts or not all(x.isidentifier() for x in parts): raise ValueError('Source must have an importable Python module name.')
    return found, source, encoding, fn, '.'.join(parts),args

def inputs_for(fn,args,limit):
    constants=[]
    for n in ast.walk(fn):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float,str):
            v=n.value
            if type(v) in (int,float) and abs(v)<=10**9 and math.isfinite(v): constants.extend([v,v-1,v+1])
            elif type(v)==str and len(v)<=60: constants.append(v)
        elif isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub) and isinstance(n.operand,ast.Constant) and type(n.operand.value) in (int,float) and abs(n.operand.value)<=10**9:
            v=-n.operand.value; constants.extend([v,v-1,v+1])
    def unique(seq):
        out=[]; seen=set()
        for v in seq:
            key=(type(v).__name__,v)
            if key not in seen: seen.add(key);out.append(v)
        return out
    domains=[]
    for a in args:
        hint=ast.unparse(a.annotation) if a.annotation else ''
        nums=unique(constants+[0,1,-1,2,-2,5,10,100,0.5,-0.5])
        ints=[v for v in nums if type(v)==int]; floats=[float(v) for v in nums if type(v) in (int,float)]
        strings=unique([v for v in constants if type(v)==str]+['','a','A','0','test',' '])
        if hint=='int': pool=ints
        elif hint=='float': pool=unique(floats)
        elif hint=='str': pool=strings
        elif hint=='bool': pool=[True,False]
        else: pool=unique(nums+[True,False,None]+strings)
        domains.append(pool[:32])
    # Interleave edge cases and cross-parameter combinations; never exhaust unbounded products.
    seen=set(); result=[]
    def add(values):
        key=json.dumps(values,ensure_ascii=True,allow_nan=False)
        if key not in seen and len(result)<limit: seen.add(key);result.append(list(values))
    for i in range(max(map(len,domains))): add([p[i%len(p)] for p in domains])
    for k,p in enumerate(domains):
        for v in p:
            values=[d[0] for d in domains];values[k]=v;add(values)
    rng=random.Random(7)
    for _ in range(limit*3): add([rng.choice(p) for p in domains])
    for values in itertools.islice(itertools.product(*domains),limit): add(values)
    return result

def _probe(root,module,mutant,inputs,timeout,cancel):
    with tempfile.TemporaryDirectory(prefix='bc-probe-') as td:
        request=Path(td)/'request.json'; response=Path(td)/'response.json'
        request.write_text(json.dumps({'module':module,'file':mutant.file,'function':mutant.function,'inputs':inputs}),encoding='utf-8')
        r=_execute([sys.executable,'-c',PROBE,str(request),str(response)],root,timeout,cancel,Path(td)/'unused.xml')
        if r['state']!='completed' or r['exit_code']!=0 or not response.is_file(): return None,r['state'] if r['state']!='completed' else 'probe_error'
        try:
            if response.stat().st_size>1_000_000: return None,'probe_output_limit'
            values=json.loads(response.read_text(encoding='utf-8'))
            if not isinstance(values,list) or len(values)!=len(inputs): return None,'probe_error'
            return values,'completed'
        except (ValueError,OSError): return None,'probe_error'

def _passing(r):
    s=r.get('tests') or {}; return r['state']=='completed' and r['exit_code']==0 and s.get('passed',0)>0 and not s.get('errors') and not s.get('failures')
def _outcomes(r): return (r.get('tests') or {}).get('case_outcomes',{})
def _summary(r): return {k:r.get(k) for k in ('state','exit_code','duration','tests')}

def repair(project,report,mutant_id,*,limit=64,timeout=15,cancel=None,progress=None):
    if not 1<=limit<=128 or not 1<=timeout<=120: raise ValueError('Invalid search or timeout limit.')
    root=Path(project).expanduser().resolve()
    if not root.is_dir(): raise ValueError('Choose an existing trusted project folder.')
    cancel=cancel or Event(); progress=progress or (lambda **kw:None)
    out={'status':'inconclusive','mutant_id':mutant_id,'attempted_inputs':0,'verified':False,'note':'Observed behavior is not a specification. Review expected values before applying. Search is bounded; no witness is not proof of equivalence.'}
    def stop(reason): out['reason']=reason;out['status']='cancelled' if cancel.is_set() else 'inconclusive';return out
    with tempfile.TemporaryDirectory(prefix='bluffcheck-repair-') as tmp:
        tmp=Path(tmp).resolve();base=tmp/'base';snapshot(root,base)
        m,source,encoding,fn,module,args=_target(base,report,mutant_id)
        changed=source[:m.start]+m.replacement+source[m.end:];compile(changed,m.file,'exec')
        out.update(file=m.file,function=m.function,original=m.original,replacement=m.replacement,parameters=[a.arg for a in args],source_sha256=hashlib.sha256(source.encode()).hexdigest())
        values=inputs_for(fn,args,limit);out['planned_inputs']=len(values)
        def workspace(name,mutated=False):
            p=tmp/name;snapshot(base,p)
            if mutated:(p/m.file).write_text(changed,encoding=encoding)
            return p
        if cancel.is_set():return stop('Cancelled.')
        progress(stage='rechecking original and surviving mutant',done=0,total=5)
        original=execute(workspace('before-original'),timeout,cancel);out['before_original']=_summary(original)
        if not _passing(original):return stop('Original test suite no longer passes.')
        mutated=execute(workspace('before-mutant',True),timeout,cancel);out['before_mutant']=_summary(mutated)
        if not _passing(mutated) or _outcomes(mutated)!=_outcomes(original):return stop('The mutant no longer survives consistently in the current project.')
        progress(stage='searching boundary and differential inputs',done=1,total=5)
        before,state=_probe(workspace('probe-original'),module,m,values,timeout,cancel)
        if before is None:return stop('Original input probe did not complete: '+state)
        after,state=_probe(workspace('probe-mutant',True),module,m,values,timeout,cancel)
        if after is None:return stop('Mutant input probe did not complete: '+state)
        out['attempted_inputs']=len(values)
        witnesses=[(v,a,b) for v,a,b in zip(values,before,after) if isinstance(a,dict) and isinstance(b,dict) and a!=b]
        out['differing_inputs']=len(witnesses)
        if not witnesses:return stop('No supported return-value difference found within the search budget.')
        progress(stage='verifying proposed regression test',done=3,total=5)
        test_name='test_bluffcheck_'+m.id
        folder='tests/' if (base/'tests').is_dir() else 'test/' if (base/'test').is_dir() else ''
        path=folder+test_name+'.py'
        if (base/path).exists():return stop('A proposed test file with this name already exists; refusing to overwrite.')
        # Verify up to three witnesses, each in fresh original and mutant copies.
        for idx,(v,a,b) in enumerate(witnesses[:3]):
            if cancel.is_set():return stop('Cancelled.')
            code=(f'# BluffCheck: review observed expected behavior before adopting.\n'
                  f'from {module} import {fn.name} as target\n\n'
                  f'def {test_name}():\n    actual = target({", ".join(repr(x) for x in v)})\n'
                  f'    assert type(actual).__name__ == {a["type"]!r}\n    assert actual == {a["value"]!r}\n')
            p=workspace(f'fix-original-{idx}');(p/path).write_text(code,encoding='utf-8')
            fixed=execute(p,timeout,cancel)
            q=workspace(f'fix-mutant-{idx}',True);(q/path).write_text(code,encoding='utf-8')
            killed=execute(q,timeout,cancel)
            old=_outcomes(original); new=_outcomes(fixed); bad=_outcomes(killed); added=set(new)-set(old)
            good=(_passing(fixed) and len(added)==1 and all(new.get(k)==v0 for k,v0 in old.items()) and set(new)==set(bad) and all(bad.get(k)==v0 for k,v0 in old.items()) and killed['state']=='completed' and killed['exit_code']==1 and not (killed.get('tests') or {}).get('errors') and all(new[k]=='passed' and bad[k]=='failed' and k.endswith('::'+test_name) for k in added))
            out.update(witness={'inputs':v,'original':a,'mutant':b},after_original=_summary(fixed),after_mutant=_summary(killed))
            if good:
                patch=''.join(difflib.unified_diff([],code.splitlines(keepends=True),fromfile='/dev/null',tofile='b/'+path))
                out.update(status='verified',verified=True,test_path=path,test_code=code,patch='diff --git a/'+path+' b/'+path+'\nnew file mode 100644\n'+patch,comparison={'before':'survived','after':'killed','scope':'One selected mutant; not a repository-wide mutation score.'})
                progress(stage='verified',done=5,total=5);return out
        return stop('A difference was observed, but proposed tests did not pass the strict full-suite verification. No patch is offered.')
