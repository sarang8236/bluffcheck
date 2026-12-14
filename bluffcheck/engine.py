"""Deterministic first-order mutation generation and trusted local execution."""
from __future__ import annotations
import ast
from . import __version__
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tokenize
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from threading import Event, Lock

IGNORED = {'.git', '.venv', 'venv', 'env', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache', 'node_modules', 'build', 'dist', '.bluffcheck', '.tox', '.nox'}
ARITH = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult, ast.Mod: ast.Mult}
COMPARE = {ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In}

@dataclass(frozen=True)
class Mutant:
    id: str
    file: str
    line: int
    column: int
    function: str
    operator: str
    original: str
    replacement: str
    start: int
    end: int


def is_test(p: Path) -> bool:
    return p.name.startswith('test_') or p.name.endswith('_test.py') or p.name == 'conftest.py' or any(x in {'tests', 'test'} for x in p.parts)


def linked(path):
    # Junctions are directory links on Windows; do not copy through them.
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def discover(root: Path, scope: str = '.', ignore: tuple[str, ...] = ()):
    root = Path(root).resolve()
    target = (root / scope).resolve()
    if not target.is_relative_to(root) or not target.exists():
        raise ValueError('Source scope must exist inside the project.')
    def allowed(path):
        rel = path.relative_to(root)
        return not linked(path) and not any(part in IGNORED or part.startswith('.') for part in rel.parts) and not any(rel.match(p) for p in ignore)
    candidates = []
    if target.is_file():
        candidates = [target]
    else:
        for directory, dirs, files in os.walk(target, followlinks=False):
            parent = Path(directory)
            dirs[:] = sorted(d for d in dirs if allowed(parent/d) and d not in {'test','tests'})
            candidates.extend(parent/f for f in files if f.endswith('.py'))
    for path in sorted(candidates):
        rel = path.relative_to(root)
        if path.suffix == '.py' and path.is_file() and allowed(path) and not is_test(rel) and path.resolve().is_relative_to(root):
            yield path


def alternatives(node):
    if isinstance(node, ast.BinOp) and type(node.op) in ARITH:
        n = copy.deepcopy(node); n.op = ARITH[type(node.op)]()
        yield 'arithmetic', n
    if isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            if type(op) in COMPARE:
                n = copy.deepcopy(node); n.ops[i] = COMPARE[type(op)]()
                yield 'comparison', n
    if isinstance(node, ast.BoolOp):
        n = copy.deepcopy(node); n.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        yield 'boolean', n
    if isinstance(node, ast.Constant):
        if type(node.value) is bool:
            yield 'boolean', ast.Constant(not node.value)
        elif type(node.value) is int:
            for value in sorted({node.value + 1, node.value - 1}):
                yield 'constant', ast.Constant(value)
        elif isinstance(node.value, str) and node.value:
            yield 'constant', ast.Constant('')
    if isinstance(node, (ast.If, ast.While, ast.IfExp)):
        yield 'condition', ast.UnaryOp(op=ast.Not(), operand=copy.deepcopy(node.test))
    if isinstance(node, ast.Return) and node.value is not None:
        if not (isinstance(node.value, ast.Constant) and node.value.value is None):
            yield 'return', ast.Constant(None)


def read_source(path):
    with tokenize.open(path) as f:
        return f.read(), f.encoding


def plan(root: Path, scope='.', ignore=(), operators=()):
    root = Path(root).resolve()
    mutants, warnings = [], []
    for path in discover(root, scope, tuple(ignore)):
        rel = path.relative_to(root).as_posix()
        try:
            source, _ = read_source(path); tree = ast.parse(source)
        except (SyntaxError, UnicodeError, OSError, RecursionError, ValueError) as exc:
            warnings.append(f'{rel}: {exc}'); continue
        lines = [line + '\n' for line in source.split('\n')]
        offsets = [0]
        for line in lines: offsets.append(offsets[-1] + len(line))
        def offset(line, col):
            return offsets[line-1] + len(lines[line-1].encode('utf-8')[:col].decode('utf-8'))
        def visit(node, function='<module>'):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function = node.name
            # Never mutate docstrings, pattern literals or annotation expressions.
            if isinstance(node, (ast.pattern, ast.arg)):
                return
            if isinstance(node, ast.JoinedStr):
                for child in node.values:
                    if isinstance(child, ast.FormattedValue): visit(child, function)
                return
            if isinstance(node, ast.FormattedValue):
                visit(node.value, function)
                if node.format_spec: visit(node.format_spec, function)
                return
            for operator, replacement in alternatives(node):
                if operators and operator not in operators: continue
                target = node.test if operator == 'condition' else node.value if operator == 'return' else node
                if not hasattr(target, 'lineno'): continue
                start, end = offset(target.lineno, target.col_offset), offset(target.end_lineno, target.end_col_offset)
                original = source[start:end]; new = '(' + ast.unparse(replacement) + ')'
                ident = hashlib.sha256(f'{rel}:{start}:{end}:{operator}:{new}'.encode()).hexdigest()[:16]
                mutants.append(Mutant(ident, rel, target.lineno, target.col_offset, function, operator, original, new, start, end))
            for field, child in ast.iter_fields(node):
                if field in {'annotation', 'returns', 'type_params', 'decorator_list', 'pattern'}: continue
                if isinstance(child, ast.AST): visit(child, function)
                elif isinstance(child, list):
                    for idx, item in enumerate(child):
                        if not isinstance(item, ast.AST): continue
                        if field == 'body' and idx == 0 and isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str): continue
                        visit(item, function)
        visit(tree)
    return list({m.id:m for m in mutants}.values()), warnings


def snapshot(root, target):
    # Bounded snapshots prevent accidental traversal of enormous local trees.
    # These limits are convenience safeguards, not hostile-code isolation.
    total_bytes = total_files = 0
    root = Path(root).resolve(); target = Path(target)
    def ignored(directory, names):
        nonlocal total_bytes, total_files
        excluded = []
        for n in names:
            p = Path(directory)/n
            if n in IGNORED or (n.startswith('.') and n not in {'.coveragerc'}) or linked(p) or not p.resolve().is_relative_to(root) or not (p.is_file() or p.is_dir()):
                excluded.append(n); continue
            if p.is_file():
                total_files += 1; total_bytes += p.stat().st_size
                if total_files > 50000 or total_bytes > 512*1024*1024:
                    raise ValueError('Project snapshot exceeds 50,000 files or 512 MiB. Use a smaller trusted project directory.')
        return excluded
    if target.resolve().is_relative_to(root):
        raise ValueError('Project cannot contain the temporary execution directory.')
    shutil.copytree(root, target, ignore=ignored)


def execute(root, timeout, cancel, coverage_path=None, *, turbo_contexts=False, priority=None, early_stop=False):
    args = [sys.executable, '-m', 'pytest', '-q', '--disable-warnings', '-p', 'no:cacheprovider']
    if coverage_path:
        args = [sys.executable, '-m', 'coverage', 'run', '--data-file', str(coverage_path), '-m', 'pytest', '-q', '--disable-warnings', '-p', 'no:cacheprovider']
    with tempfile.TemporaryDirectory(prefix='bluffcheck-junit-') as jd:
        junit = Path(jd)/'results.xml'
        args += ['--junitxml', str(junit)]
        use_plugin = turbo_contexts or bool(priority)
        if use_plugin: args += ['-p', 'bc_turbo_plugin']
        if turbo_contexts: args += ['--bc-contexts']
        if priority:
            focus=Path(jd)/'priority.json'; focus.write_text(json.dumps(sorted(priority)),encoding='utf-8')
            args += ['--bc-priority',str(focus)]
        if early_stop: args += ['--maxfail=1']
        return _execute(args, root, timeout, cancel, junit, plugin=use_plugin) if use_plugin else _execute(args, root, timeout, cancel, junit)

def _execute(args, root, timeout, cancel, junit, *, plugin=False):
    env = {k:v for k,v in os.environ.items() if k in {'PATH','SYSTEMROOT','WINDIR','TEMP','TMP','TMPDIR','LANG','LC_ALL','LD_LIBRARY_PATH','VIRTUAL_ENV'}}
    env.update(PYTHONPATH=os.pathsep.join([str(root), str(root/'src')]), PYTHONDONTWRITEBYTECODE='1', PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
    if plugin: env['PYTHONPATH'] += os.pathsep + str(Path(__file__).resolve().parent)
    start = time.monotonic()
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(args, cwd=root, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=os.name!='nt')
        state = 'completed'
        while proc.poll() is None:
            if cancel.is_set() or time.monotonic()-start > timeout:
                state = 'cancelled' if cancel.is_set() else 'timed_out'
                if os.name != 'nt':
                    try: os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                else:
                    try:
                        subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5, check=False)
                    except (OSError, subprocess.TimeoutExpired): pass
                    if proc.poll() is None: proc.kill()
                proc.wait(); break
            time.sleep(.025)
        log.seek(0, 2); size = log.tell(); log.seek(max(0,size-4000)); output = log.read().decode(errors='replace')
    stats = None
    try:
        tree = ET.parse(junit)
        suites = list(tree.getroot().iter('testsuite'))
        stats = {k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
        stats['passed'] = max(0,stats['tests']-stats['failures']-stats['errors']-stats['skipped'])
        stats['case_ids'] = sorted([case.get('classname','')+'::'+case.get('name','') for case in tree.getroot().iter('testcase')])
        stats['case_outcomes'] = {case.get('classname','')+'::'+case.get('name',''): ('error' if case.find('error') is not None else 'failed' if case.find('failure') is not None else 'skipped' if case.find('skipped') is not None else 'passed') for case in tree.getroot().iter('testcase')}
        stats['skipped_ids'] = sorted([case.get('classname','')+'::'+case.get('name','') for case in tree.getroot().iter('testcase') if case.find('skipped') is not None])
    except (OSError, ET.ParseError, ValueError): pass
    return {'state':state,'exit_code':proc.returncode,'duration':round(time.monotonic()-start,3),'output':output,'tests':stats}

def classify_execution(result, baseline):
    if result['state'] != 'completed': return result['state']
    stats = result.get('tests')
    before = baseline.get('tests')
    if not stats or not before or stats['errors']: return 'execution_error'
    if result['exit_code'] == 1 and stats['failures'] > 0:
        # Turbo can stop early, but newly introduced test identities are not evidence.
        known=before.get('case_ids'); seen=stats.get('case_ids')
        if known is not None and seen is not None:
            if Counter(seen)-Counter(known): return 'execution_error'
            if before.get('case_outcomes') and any(before['case_outcomes'].get(k) != 'passed' for k,v in stats.get('case_outcomes',{}).items() if v=='failed'): return 'execution_error'
        return 'killed'
    if result['exit_code'] == 0 and stats['tests'] == before['tests'] and stats['passed'] == before['passed'] and stats['skipped'] == before['skipped'] and stats.get('case_ids') == before.get('case_ids') and stats.get('skipped_ids') == before.get('skipped_ids'): return 'survived'
    return 'execution_error'


def summarize(results):
    counts = dict(Counter(x['status'] for x in results))
    eligible = sum(counts.get(s,0) for s in ('killed','survived','not_covered'))
    return {'counts':counts,'eligible':eligible,'score':round(100*counts.get('killed',0)/eligible,2) if eligible else None}


def analyze(project, *, scope='.', workers=2, timeout=15, max_mutants=100, ignore=(), operators=(), cancel=None, progress=None, functions=(), source_files=None, turbo=False, reuse_cache=False, cache_dir=None):
    if reuse_cache and not turbo: raise ValueError('Cache reuse requires Turbo mode.')
    root = Path(project).expanduser().resolve()
    if not root.is_dir(): raise ValueError('Project must be an existing directory.')
    target=(root / scope).resolve()
    if not target.is_relative_to(root) or not target.exists(): raise ValueError('Source scope must exist inside the project.')
    if not 1 <= workers <= 8 or not 1 <= timeout <= 300 or not 1 <= max_mutants <= 1000: raise ValueError('Invalid worker, timeout or mutant limit.')
    cancel = cancel or Event(); progress = progress or (lambda **kw: None)
    started = time.monotonic()
    selected_files = None if source_files is None else set(source_files)
    report = {'engine_version':__version__,'scoring_policy':'junit-conservative-v2','project':root.name,'configuration':{'scope':scope,'workers':workers,'timeout':timeout,'max_mutants':max_mutants,'operators':list(operators),'ignore':list(ignore),**({'functions':list(functions)} if functions else {})},'results':[], 'score':None,'counts':{},'eligible':0,'coverage':None,'warnings':[],'status':'running'}
    if selected_files is not None: report['configuration']['source_files'] = sorted(selected_files)
    if turbo:
        from . import turbo as tools
        report['configuration'].update(turbo=True,reuse_cache=bool(reuse_cache))
        report['turbo']={'cache_enabled':bool(reuse_cache),'cache_hits':0,'executed_mutants':0,'prioritized_mutants':0,'fallback_mutants':0,'rejected_priorities':0,'priority_checks':0,'mapped_lines':0,'note':tools.NOTE}
        report['warnings'].append(tools.NOTE)
    cache=None
    contexts={}
    checked_priorities={}; priority_lock=Lock()

    def finish(status):
        report.update(status=status,duration=round(time.monotonic()-started,3)); report.update(summarize(report['results']))
        if turbo:
            rows=report['results']; t=report['turbo']
            t.update(cache_hits=sum(bool(r.get('cache_hit')) for r in rows),executed_mutants=sum('execution' in r and not r.get('cache_hit') for r in rows),prioritized_mutants=sum(bool(r.get('prioritized_tests')) for r in rows),fallback_mutants=sum(bool(r.get('fallback')) for r in rows),rejected_priorities=sum(bool(r.get('priority_rejected')) for r in rows),priority_checks=len(checked_priorities))
            if cache is not None: cache.prune()
        return report
    if cancel.is_set(): return finish('cancelled')
    with tempfile.TemporaryDirectory(prefix='bluffcheck-') as temp:
        temp = Path(temp).resolve()  # Windows TEMP may use an 8.3 alias.
        base = temp/'base'; progress(stage='preparing',done=0,total=0); snapshot(root,base)
        progress(stage='baseline',done=0,total=0)
        covfile = Path(temp)/'coverage.data'
        baseline_root = temp/'baseline'; snapshot(base,baseline_root)
        baseline_root = baseline_root.resolve()
        baseline = execute(baseline_root,timeout,cancel,covfile,turbo_contexts=True) if turbo else execute(baseline_root,timeout,cancel,covfile)
        if turbo and (baseline['state']=='completed' and baseline['exit_code']!=0):
            # Unsupported coverage configuration or plugin conflicts: retry without contexts on a fresh copy.
            report['warnings'].append('Context-enabled baseline failed; retrying standard baseline without prioritization.')
            shutil.rmtree(baseline_root); snapshot(base,baseline_root); covfile.unlink(missing_ok=True)
            baseline=execute(baseline_root,timeout,cancel,covfile)
        report['baseline']=baseline
        if baseline['state']!='completed' or baseline['exit_code'] != 0 or not baseline.get('tests') or not baseline['tests']['passed']:
            report['warnings'].append('Baseline must contain at least one passing test and a valid test report.')
            return finish('cancelled' if cancel.is_set() else 'baseline_failed')
        covered = {}; executable = {}; coverage_ok = False
        try:
            import coverage
            cov = coverage.Coverage(data_file=str(covfile)); cov.load()
            data = cov.get_data(); coverage_ok = bool(data.measured_files())
            for file in data.measured_files():
                p=Path(file).resolve()
                if p.is_relative_to(baseline_root):
                    rel=p.relative_to(baseline_root).as_posix(); covered[rel]=set(data.lines(file) or [])
                    if turbo:
                        contexts[rel]={n:tuple(c for c in values if '::' in c) for n,values in data.contexts_by_lineno(file).items()}

                elif p.is_relative_to(root) and not any(part in IGNORED for part in p.relative_to(root).parts):
                    report['warnings'].append('Baseline executed code from the original project instead of its temporary copy. Check editable imports and absolute paths.')
                    return finish('baseline_failed')
            files = [p for p in discover(baseline_root,scope,tuple(ignore)) if selected_files is None or p.relative_to(baseline_root).as_posix() in selected_files]; hit=total=0
            for path in files:
                _, statements, _, missing, _ = cov.analysis2(str(path)); total+=len(statements); hit+=len(set(statements)-set(missing))
                executable[path.relative_to(baseline_root).as_posix()] = set(statements)
            report['coverage']=round(100*hit/total,2) if total else None
        except Exception as exc: report['warnings'].append(f'Coverage unavailable: {exc}'); coverage_ok=False
        if turbo:
            report['turbo']['mapped_lines']=sum(bool(v) for lines in contexts.values() for v in lines.values())
            if reuse_cache and not cancel.is_set():
                try:
                    cache=tools.ResultCache(cache_dir or tools.default_cache(),tools.fingerprint(base,root,report['configuration'],baseline))
                except (OSError,ValueError,TypeError) as exc:
                    report['warnings'].append(f'Turbo cache unavailable; continuing without reuse: {exc}'); report['turbo']['cache_enabled']=False
        if cancel.is_set(): return finish('cancelled')
        progress(stage='planning',done=0,total=0)
        if selected_files is None:
            mutants,warnings = plan(base,scope,ignore,operators)
        else:
            mutants,warnings = [],[]
            for file in sorted(selected_files):
                if not (base/file).is_file():
                    warnings.append(f'{file}: selected file missing from snapshot'); continue
                batch,notes=plan(base,file,ignore,operators); mutants.extend(batch); warnings.extend(notes)
        report['warnings']+=warnings
        report['planning_warnings']=len(warnings)
        if functions:
            # For focused self-analysis, interleave requested functions rather than spending
            # the entire bounded mutation budget on the first function in source order.
            buckets=[[m for m in mutants if m.function==f] for f in dict.fromkeys(functions)]
            mutants=[bucket[i] for i in range(max(map(len,buckets),default=0)) for bucket in buckets if i<len(bucket)]
        if not coverage_ok: report['warnings'].append('Coverage could not be verified; all selected mutants will be executed.')
        if not mutants: report['warnings'].append('No supported mutation opportunities were found in the selected scope.')
        report['generated']=len(mutants); selected=mutants[:max_mutants]; report['selected']=len(selected); report['omitted']=len(mutants)-len(selected)
        # Preserve bounded source evidence from the frozen snapshot, never reread changed live source.
        report['source_snapshots'] = {}; remaining = 512_000
        for file in sorted({m.file for m in selected}):
            path=base/file
            try:
                if path.stat().st_size > min(80_000,remaining): continue
                text,_=read_source(path); size=len(text.encode('utf-8'))
                if size>min(80_000,remaining) or text.count('\n')>2500: continue
                report['source_snapshots'][file]=text; remaining-=size
            except (OSError,UnicodeError): continue
        def run(m):
            row=asdict(m)
            if cancel.is_set(): return dict(row,status='cancelled')
            # Only classify an uncovered line when coverage recorded that source file.
            if coverage_ok and m.file in covered and '\n' not in m.original and m.line in executable.get(m.file,set()) and m.line not in covered[m.file]: return dict(row,status='not_covered')
            priority=contexts.get(m.file,{}).get(m.line,()) if turbo and coverage_ok else ()
            key=cache.key(row,priority) if cache else None
            if cache:
                cached=cache.read(key)
                if cached:
                    try:
                        if classify_execution(cached['execution'],baseline)==cached['status']:
                            return dict(row,**cached,cache_hit=True)
                    except (KeyError,TypeError,ValueError,AttributeError):
                        pass  # Malformed cache evidence must not abort a fresh analysis.
            try:
                rejected=False
                if priority:
                    group=tuple(sorted(set(priority)))
                    # Check each reordered baseline once before using it. This catches
                    # common order-dependent suites without claiming equivalence for all mutants.
                    with priority_lock:
                        if group not in checked_priorities and not cancel.is_set():
                            with tempfile.TemporaryDirectory(dir=temp,prefix='priority-check-') as d:
                                check_root=Path(d)/'project'; snapshot(base,check_root)
                                check=execute(check_root,timeout,cancel,priority=group)
                            checked_priorities[group]=classify_execution(check,baseline)=='survived'
                        rejected=not checked_priorities.get(group,False)
                    if rejected: priority=()
                if cancel.is_set(): return dict(row,status='cancelled')
                with tempfile.TemporaryDirectory(dir=temp,prefix='mutant-') as d:
                    work=Path(d)/'project'; snapshot(base,work); path=work/m.file; source,encoding=read_source(path)
                    changed=source[:m.start]+m.replacement+source[m.end:]
                    try: compile(changed,str(path),'exec')
                    except (SyntaxError,ValueError) as exc: return dict(row,status='invalid',error=str(exc))
                    path.write_text(changed,encoding=encoding)
                    result=execute(work,timeout,cancel,priority=priority,early_stop=True) if turbo and not rejected else execute(work,timeout,cancel)
                    status = classify_execution(result, baseline)
                    if not turbo: return dict(row,status=status,execution=result)
                    fallback=rejected
                    # A prioritized surviving run or abnormal run needs the original ordering and a fresh copy.
                    actual=(result.get('tests') or {}).get('case_outcomes',{})
                    expected=baseline['tests'].get('case_outcomes',{})
                    valid_failure=bool(actual and set(actual)<=set(expected) and any(v=='failed' and expected.get(k)=='passed' for k,v in actual.items()))
                    if ((priority and status=='survived') or status=='execution_error' or (status=='killed' and not valid_failure)) and not cancel.is_set():
                        fallback=True; shutil.rmtree(work); snapshot(base,work)
                        (work/m.file).write_text(changed,encoding=encoding)
                        result=execute(work,timeout,cancel); status=classify_execution(result,baseline)
                    entry=dict(row,status=status,execution=result,cache_hit=False,prioritized_tests=len(priority),fallback=fallback,priority_rejected=rejected)
                    if cache and not cancel.is_set(): cache.write(key,entry)
                    return entry
            except Exception as exc: return dict(row,status='execution_error',error=str(exc))
        progress(stage='executing',done=0,total=len(selected))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures={pool.submit(run,m):m for m in selected}
            for future in as_completed(futures):
                report['results'].append(future.result()); progress(stage='executing',done=len(report['results']),total=len(selected))
        report['results'].sort(key=lambda x:(x['file'],x['line'],x['id']))
        return finish('cancelled' if cancel.is_set() else 'completed')
