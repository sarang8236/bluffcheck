"""Read-only local Git integration. No credentials, network, hooks or shell commands."""
from pathlib import Path
import os
import re
import subprocess
from .engine import discover

SLUG = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*')
SHA = re.compile(r'[0-9a-fA-F]{40}')


def git(root, *args, optional=False):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    # Match normal Git line-ending conversion, including system core.autocrlf.
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    try:
        p = subprocess.run(['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', '-C', str(root), *args], capture_output=True, timeout=15, env=env)
    except FileNotFoundError as e:
        raise ValueError('Git is not installed or is not on PATH.') from e
    except subprocess.TimeoutExpired as e:
        raise ValueError('Git inspection timed out.') from e
    if p.returncode:
        if optional: return None
        raise ValueError('Git could not resolve the repository or reference. Check the folder and fetch the base branch if needed.')
    if len(p.stdout)>8_000_000: raise ValueError('Git output exceeds the inspection limit.')
    return p.stdout.decode('utf-8', errors='surrogateescape')


def github_slug(remote):
    # Never return the raw remote: HTTPS URLs can contain credentials.
    m = re.fullmatch(r'(?:https://(?:[^/@\s]+@)?github\.com/|git@github\.com:|ssh://git@github\.com/)([^\s?#]+)', remote or '', re.I)
    if not m: return None
    slug = m.group(1).removesuffix('.git')
    return slug if SLUG.fullmatch(slug) and all(x not in {'.','..'} for x in slug.split('/')) else None


def repository(project, base=None, scope='.'):
    root = Path(project).expanduser().resolve()
    if not root.is_dir(): raise ValueError('Choose an existing local Git repository folder.')
    top = Path(git(root, 'rev-parse','--show-toplevel').strip()).resolve()
    if root != top: raise ValueError('Choose the repository root, not a subfolder.')
    head = git(root,'rev-parse','--verify','HEAD').strip()
    branch = (git(root,'symbolic-ref','--quiet','--short','HEAD',optional=True) or '').strip() or '(detached HEAD)'
    slug = github_slug((git(root,'remote','get-url','origin',optional=True) or '').strip())
    dirty = bool(git(root,'status','--porcelain=v1','-z','--untracked-files=normal','--ignore-submodules=all'))
    result = {'project':str(root),'branch':branch,'head':head,'github':slug,'url':f'https://github.com/{slug}' if slug else None,'dirty':dirty,'base_ref':base,'files':[]}
    if base is None: return result
    if not base or len(base)>256 or base.startswith('-') or any(ord(c)<32 for c in base): raise ValueError('Enter a valid Git base reference.')
    ref = git(root,'rev-parse','--verify','--end-of-options',base+'^{commit}').strip()
    anchor = git(root,'merge-base',head,ref).strip()
    # Compare merge base to current worktree (committed, staged, unstaged and untracked).
    raw = git(root,'diff','--no-ext-diff','--no-textconv','--no-renames','--name-only','-z','--diff-filter=ACMRT',anchor,'--')
    new = git(root,'ls-files','--others','--exclude-standard','-z','--')
    names = set(raw.split('\0')+new.split('\0'))-{''}
    files = sorted(p.relative_to(root).as_posix() for p in discover(root,scope) if p.relative_to(root).as_posix() in names)
    if len(files)>1000: raise ValueError('More than 1000 changed source files; narrow the source scope.')
    result.update(base_commit=ref,merge_base=anchor,files=files,changed_paths=len(names))
    return result


def gate(report, threshold):
    reasons=[]
    if report.get('configuration',{}).get('turbo') or report.get('turbo'): reasons.append('Turbo feedback is experimental; rerun in standard mode for quality gates.')
    if report['status']!='completed': reasons.append('Analysis did not complete.')
    if report.get('score') is None: reasons.append('No eligible mutation score.')
    elif report['score']<threshold: reasons.append('Score is below the configured threshold.')
    if report.get('omitted',0): reasons.append('Mutation budget omitted candidates.')
    if any(report['counts'].get(s,0) for s in ('invalid','timed_out','execution_error','cancelled')): reasons.append('Unresolved mutation results remain.')
    if report.get('planning_warnings'): reasons.append('Some source could not be planned.')
    return {'passed':not reasons,'threshold':threshold,'reasons':reasons}


def summary(report, threshold):
    g=gate(report,threshold)
    # Intentionally exclude source, paths, output, credentials and repository URLs.
    out=['# BluffCheck quality gate','',f'**Result:** {"PASS" if g["passed"] else "FAIL"}', '', f'- Mutation score: {report.get("score") if report.get("score") is not None else "unavailable"}',f'- Required score: {threshold}%',f'- Eligible mutants: {report.get("eligible",0)}',f'- Omitted mutants: {report.get("omitted",0)}']
    for s in ('killed','survived','not_covered','invalid','timed_out','execution_error','cancelled'):
        out.append(f'- {s}: {report["counts"].get(s,0)}')
    if report.get('git'): out.append(f'- Changed Python source files selected: {len(report["git"]["files"])} (whole-file scope)')
    out+=['',*['- '+s for s in g['reasons']], '', 'Mutation score is evidence, not proof of correctness. No source code is included in this summary.']
    return '\n'.join(out)+'\n'


def workflow(slug, commit, threshold=70, max_mutants=100, install='editable'):
    if not SLUG.fullmatch(slug) or not SHA.fullmatch(commit) or not github_slug('https://github.com/'+slug): raise ValueError('Enter a GitHub owner/repository and a full 40-character engine commit SHA.')
    if not 0<=threshold<=100 or not 1<=max_mutants<=1000: raise ValueError('Invalid quality gate or mutation limit.')
    installs={'editable':'python -m pip install -e .','requirements':'python -m pip install -r requirements.txt','none':'echo "No project dependency installation configured"'}
    if install not in installs: raise ValueError('Invalid dependency installation option.')
    return f'''name: BluffCheck mutation gate
on:
  pull_request:
  workflow_dispatch:
permissions:
  contents: read
jobs:
  mutation-gate:
    runs-on: ubuntu-latest
    timeout-minutes: 25
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install project and pinned BluffCheck engine
        run: |
          {installs[install]}
          python -m pip install "bluffcheck @ git+https://github.com/{slug}.git@{commit}"
      - name: Run mutation quality gate
        env:
          BASE_SHA: ${{{{ github.event.pull_request.base.sha }}}}
        shell: bash
        run: |
          args=()
          if [[ -n "$BASE_SHA" ]]; then args+=(--changed-from "$BASE_SHA"); fi
          bluffcheck run . --trust-project --min-score {threshold} --max-mutants {max_mutants} --summary "$GITHUB_STEP_SUMMARY" "${{args[@]}}"
'''


def pull_requests(slug):
    """Use the user's separately authenticated GitHub CLI, with explicit UI consent."""
    if github_slug('https://github.com/'+slug)!=slug: raise ValueError('Invalid GitHub repository.')
    try:
        p=subprocess.run(['gh','pr','list','--repo','github.com/'+slug,'--state','open','--limit','20','--json','number,title,headRefName,baseRefName,isDraft'],capture_output=True,timeout=20)
    except FileNotFoundError as e: raise ValueError('Install GitHub CLI and run gh auth login first.') from e
    except subprocess.TimeoutExpired as e: raise ValueError('GitHub request timed out.') from e
    if p.returncode: raise ValueError('GitHub request failed. Check gh auth status, repository access and your network.')
    if len(p.stdout)>1_000_000: raise ValueError('GitHub response too large.')
    import json
    try:
        rows=json.loads(p.stdout)
        return [{'number':r['number'],'title':r['title'],'head':r['headRefName'],'base':r['baseRefName'],'draft':r['isDraft'],'url':f'https://github.com/{slug}/pull/{r["number"]}'} for r in rows[:20] if type(r['number']) is int and r['number']>0]
    except (ValueError,TypeError,KeyError) as e: raise ValueError('Unexpected GitHub response.') from e
