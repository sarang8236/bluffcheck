"""Read-only project inspection and evidence-derived report summaries."""
from pathlib import Path
import os
from collections import Counter, defaultdict
from .engine import IGNORED, linked, is_test


def inspect_project(project, scope='.', limit=10000):
    root=Path(project).expanduser().resolve()
    if not root.is_dir(): raise ValueError('Choose an existing project folder on this computer.')
    target=(root/scope).resolve()
    if not target.is_relative_to(root) or not target.exists():
        raise ValueError('Source scope must exist inside the project.')
    if target.is_file() and target.suffix!='.py': raise ValueError('Source scope must be a Python file or directory.')
    source=tests=seen=0; truncated=False
    for directory, dirs, files in os.walk(root, followlinks=False):
        parent=Path(directory)
        dirs[:]=sorted(d for d in dirs if d not in IGNORED and not d.startswith('.') and not linked(parent/d))
        seen+=len(dirs)+len(files)+1
        if seen>limit: truncated=True; break
        for f in files:
            p=parent/f
            if p.suffix!='.py' or linked(p): continue
            rel=p.relative_to(root)
            if is_test(rel):
                if f!='conftest.py': tests+=1
            elif p==target or p.is_relative_to(target): source+=1
    configs=[f for f in ('pyproject.toml','pytest.ini','setup.cfg','tox.ini','requirements.txt') if (root/f).is_file()]
    warnings=[]
    if not source: warnings.append('No Python source files found in the inspected scope.')
    if not tests: warnings.append('No conventionally named pytest test files found. Custom pytest discovery may still work.')
    if truncated: warnings.append('Inspection stopped at the file limit; counts are partial.')
    return dict(path=str(root),project=root.name,source_files=source,test_files=tests,configuration=configs,warnings=warnings,truncated=truncated)


def report_insights(report):
    grouped=defaultdict(Counter)
    for result in report.get('results',[]): grouped[result['file']][result['status']]+=1
    files=[]
    for file, counts in grouped.items():
        eligible=sum(counts[s] for s in ('killed','survived','not_covered'))
        unresolved=sum(n for s,n in counts.items() if s not in ('killed','survived','not_covered'))
        files.append(dict(file=file,eligible=eligible,killed=counts['killed'],survived=counts['survived'],not_covered=counts['not_covered'],unresolved=unresolved,score=round(100*counts['killed']/eligible,2) if eligible else None))
    files.sort(key=lambda x:(-x['survived']-x['not_covered'],-x['unresolved'],x['file']))
    return files
