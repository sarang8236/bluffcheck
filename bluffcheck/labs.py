"""Bounded, trusted-local engineering tools. No external APIs or source uploads."""
from __future__ import annotations
import ast
from collections import Counter, defaultdict
from pathlib import Path
import tempfile
import time
import shutil
import os
import threading
from .engine import analyze, execute, snapshot, discover, read_source, is_test, linked


def recommendation(row):
    if row['status'] == 'not_covered': return 'Exercise this line or branch first, then assert its observable behavior.'
    if row['status'] != 'survived': return 'Review the execution outcome before proposing a test.'
    op = row.get('operator'); original = row.get('original','')
    if op == 'comparison':
        try:
            tree=ast.parse(original,mode='eval').body
            if isinstance(tree,ast.Compare):
                for node in [tree.left,*tree.comparators]:
                    if isinstance(node,ast.Constant) and type(node.value) is int:
                        n=node.value
                        return f'Try boundary inputs {n-1}, {n}, {n+1}; assert the expected outcome on each side of the comparison.'
        except (SyntaxError,ValueError): pass
        return 'Test equality and values immediately above and below the comparison boundary.'
    return {'arithmetic':'Try nonzero, unequal operands, negative values and zero where valid; assert the exact result.', 'boolean':'Test each operand independently with true and false values; assert the resulting decision.', 'constant':'Choose inputs that expose this changed constant and assert the exact output.', 'condition':'Exercise both sides of the original condition and assert their observable effects.', 'return':'Assert the exact return value and type, not merely that the call succeeds.'}.get(op,'Choose inputs that distinguish original and changed behavior; assert the result.')


def intelligence(report):
    groups=defaultdict(Counter); lines=defaultdict(lambda:defaultdict(list)); tips=[]
    for row in report.get('results',[]):
        groups[row['operator']][row['status']]+=1
        lines[row['file']][row['line']].append({'id':row['id'],'status':row['status']})
        if row['status'] in {'survived','not_covered'}:
            tips.append({k:row[k] for k in ('id','file','line','operator','status','original','replacement')} | {'advice':recommendation(row)})
    operators=[]
    for op, counts in sorted(groups.items()):
        eligible=sum(counts[s] for s in ('killed','survived','not_covered'))
        operators.append({'operator':op,'counts':dict(counts),'eligible':eligible,'score':round(100*counts['killed']/eligible,2) if eligible else None,'unresolved':sum(counts.values())-eligible})
    return {'operators':operators,'lines':{f:dict(v) for f,v in lines.items()},'recommendations':tips,'sources':report.get('source_snapshots',{}),'snapshot_note':'Source is captured at analysis time. Older or oversized files may show expression evidence only.'}


def xray(project,scope='.'):
    root=Path(project).expanduser().resolve()
    paths=list(discover(root,scope))
    # Static source modules only. Bounded graph, no imports or execution.
    warnings=['Graph truncated to 150 source files.'] if len(paths)>150 else []
    paths=paths[:150]; nodes=[]; imports=[]; names={}
    for p in paths:
        rel=p.relative_to(root).as_posix(); mod=rel[:-3].replace('/','.')
        if mod.startswith('src.'): mod=mod[4:]
        if mod.endswith('.__init__'): mod=mod[:-9]
        if p.stat().st_size>256000: warnings.append(f'Skipped oversized file: {rel}'); continue
        try: tree=ast.parse(read_source(p)[0])
        except (SyntaxError,UnicodeError,OSError) as exc: warnings.append(f'{rel}: {exc}'); continue
        names[mod]=rel; nodes.append({'id':rel,'module':mod,'functions':sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for n in ast.walk(tree))})
        for n in ast.walk(tree):
            if isinstance(n,ast.Import): imports.extend((rel,a.name) for a in n.names)
            elif isinstance(n,ast.ImportFrom):
                package=mod.split('.') if p.name=='__init__.py' else mod.split('.')[:-1]
                if n.level and n.level>len(package)+1: continue
                prefix='.'.join(package[:len(package)-n.level+1]) if n.level else ''
                base='.'.join(x for x in (prefix,n.module) if x)
                imports.append((rel,base)); imports.extend((rel,'.'.join(x for x in (base,a.name) if x)) for a in n.names)
    edges=sorted({(a,names[b]) for a,b in imports if b in names and a!=names[b]})
    return {'nodes':nodes,'edges':[{'source':a,'target':b} for a,b in edges],'warnings':warnings,'limit':150,'method':'Static local import graph; dynamic imports, external packages and runtime calls are not resolved.'}


def flaky(project, repeats, timeout, cancel, progress):
    root=Path(project).expanduser().resolve(); runs=[]; cases=defaultdict(list)
    with tempfile.TemporaryDirectory(prefix='bluffcheck-flaky-') as d:
        base=Path(d)/'base'; snapshot(root,base)
        for i in range(repeats):
            if cancel.is_set(): break
            progress(stage='repeating tests',done=i,total=repeats)
            with tempfile.TemporaryDirectory(dir=d) as w:
                copy=Path(w)/'project'; snapshot(base,copy); result=execute(copy,timeout,cancel)
            runs.append({'state':result['state'],'exit_code':result['exit_code'],'duration':result['duration'],'tests':result.get('tests')})
            # Missing cases and infrastructure failures are not evidence of flakiness.
            if result['state']=='completed' and result['exit_code'] in (0,1) and result.get('tests'):
                for case,state in result['tests'].get('case_outcomes',{}).items(): cases[case].append({'run':i+1,'outcome':state})
    findings=[{'test':case,'outcomes':outcomes} for case,outcomes in sorted(cases.items()) if {'passed','failed'} <= {x['outcome'] for x in outcomes}]
    return {'runs':runs,'findings':findings,'requested':repeats,'note':'Only observed pass/fail variation is flagged. No observed flakes is not proof of stability; skipped, missing and errored cases are inconclusive.'}


def benchmark(project, scope, timeout, max_mutants, cancel, progress):
    trials=[]
    with tempfile.TemporaryDirectory(prefix='bluffcheck-bench-') as d:
        base=Path(d)/'project'; snapshot(Path(project).expanduser().resolve(),base)
        for i,workers in enumerate((1,2,4)):
            if cancel.is_set(): break
            progress(stage=f'benchmark · {workers} workers',done=i,total=3)
            with MemorySampler() as memory:
                r=analyze(base,scope=scope,workers=workers,timeout=timeout,max_mutants=max_mutants,cancel=cancel)
            trials.append({'workers':workers,'peak_rss_mib':memory.peak,'duration':r['duration'],'score':r['score'],'status':r['status'],'counts':r['counts'],'selected':r.get('selected',0),'omitted':r.get('omitted',0),'signature':sorted((x['id'],x['status']) for x in r['results'])})
    baseline=trials[0] if trials else None
    for t in trials:
        comparable=bool(baseline and t['status']==baseline['status']=='completed' and t['selected'] and t['signature']==baseline['signature'])
        t['comparable']=comparable;t['speedup']=round(baseline['duration']/t['duration'],2) if comparable and t['duration'] else None
        t['throughput']=round(t['selected']/t['duration'],2) if t['duration'] and t['status']=='completed' else None
    for t in trials: t.pop('signature')
    return {'trials':trials,'note':'Single trial per worker setting on one frozen project snapshot. Wall-clock time includes preparation and baseline. Results vary with system load; Peak RSS is sampled for the parent process and its child processes every 50 ms; shared memory may be counted more than once and short peaks may be missed.'}


def mirror(timeout,max_mutants,cancel,progress):
    # Test the real installed engine, with a bundled focused contract suite.
    from . import engine
    with tempfile.TemporaryDirectory(prefix='bluffcheck-mirror-') as d:
        root=Path(d)/'mirror'; root.mkdir(); pkg=root/'bluffcheck'; pkg.mkdir()
        shutil.copyfile(Path(engine.__file__),pkg/'engine.py'); shutil.copyfile(Path(__file__).with_name('__init__.py'),pkg/'__init__.py')
        shutil.copyfile(Path(__file__).with_name('mirror_contract.py'),root/'test_contract.py')
        r=analyze(root,scope='bluffcheck/engine.py',workers=2,timeout=timeout,max_mutants=max_mutants,cancel=cancel,progress=progress,functions=('summarize','alternatives','is_test','classify_execution','plan'))
        r['project']='BluffCheck engine · focused contract suite';r['mirror']=True
        return r


def playground(source, tests, timeout,max_mutants,cancel,progress):
    with tempfile.TemporaryDirectory(prefix='bluffcheck-playground-') as d:
        root=Path(d)/'playground';root.mkdir()
        (root/'solution.py').write_text(source,encoding='utf-8');(root/'test_solution.py').write_text(tests,encoding='utf-8')
        return analyze(root,workers=2,timeout=timeout,max_mutants=max_mutants,cancel=cancel,progress=progress)


class MemorySampler:
    """Sample aggregate process-tree RSS; approximate, not unique or isolated memory."""
    def __init__(self): self.peak=None; self.stop=threading.Event(); self.thread=None
    def __enter__(self):
        try:
            import psutil
        except ImportError: return self
        def sample():
            try:
                root=psutil.Process(os.getpid())
                while not self.stop.is_set():
                    total=0
                    for p in [root,*root.children(recursive=True)]:
                        try: total+=p.memory_info().rss
                        except psutil.Error: pass
                    self.peak=max(self.peak or 0,round(total/1048576,2))
                    self.stop.wait(.05)
            except psutil.Error: pass
        self.thread=threading.Thread(target=sample,daemon=True);self.thread.start();return self
    def __exit__(self,*args):
        self.stop.set()
        if self.thread: self.thread.join()
