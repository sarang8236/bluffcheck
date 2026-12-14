"""Loopback-only API. Never expose this app to the public Internet."""
import json
import math
import re
import os
from pathlib import Path
import threading
import time
import uuid
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from .engine import analyze
from . import git_integration as gi
from . import __version__
from .reports import store, export
from .insights import inspect_project, report_insights
import tempfile

app=FastAPI(title='BluffCheck',version=__version__,docs_url=None,redoc_url=None)
WEB=Path(__file__).parent/'web'; HISTORY=Path(os.environ.get('BLUFFCHECK_HISTORY',str(Path.home()/'.bluffcheck'/'runs')))
JOBS={}; LOCK=threading.Lock()

MAX_BODY = 2 * 1024 * 1024
MAX_FINISHED_JOBS = 8


def prune_jobs():
    # Called only under LOCK; analysis reports remain on disk.
    for jobs in (JOBS, LAB_JOBS):
        finished = [key for key, job in jobs.items() if job['status'] != 'running']
        for key in finished[:-MAX_FINISHED_JOBS]:
            jobs.pop(key, None)


class BoundedLocalRequests:
    """Bound incoming JSON before parsing, including chunked requests."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or scope['method'] not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            return await self.app(scope, receive, send)
        body = bytearray()
        while True:
            message = await receive()
            if message['type'] == 'http.disconnect':
                return
            chunk = message.get('body', b'')
            if len(body) + len(chunk) > MAX_BODY:
                return await JSONResponse({'detail':'Request body exceeds 2 MiB.'}, status_code=413)(scope, receive, send)
            body.extend(chunk)
            if not message.get('more_body', False):
                break
        replayed = False
        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {'type':'http.request','body':bytes(body),'more_body':False}
            return await receive()
        return await self.app(scope, replay, send)


app.add_middleware(BoundedLocalRequests)

@app.middleware('http')
async def local_only(request:Request,call_next):
    host=request.headers.get('host','')
    origin=request.headers.get('origin')
    port = re.fullmatch(r'(?:127\.0\.0\.1|localhost)(?::([0-9]{1,5}))?',host)
    if (len(request.headers.getlist('host')) != 1 or len(request.headers.getlist('origin')) > 1
            or not port or (port.group(1) is not None and not 1 <= int(port.group(1)) <= 65535)
            or (origin is not None and origin != f'http://{host}')
            or (request.url.path.startswith('/api/') and request.headers.get('sec-fetch-site') == 'cross-site')):
        response=JSONResponse({'detail':'Local access only'},status_code=403)
    elif request.method in {'POST','PUT','PATCH','DELETE'} and request.headers.getlist('x-bluffcheck-local')!=['1']:
        response=JSONResponse({'detail':'Local request header required'},status_code=403)
    else:
        response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Referrer-Policy']='no-referrer'
    response.headers['Cache-Control']='no-store'
    response.headers['Cross-Origin-Resource-Policy']='same-origin'
    # Existing inline CSS is necessary for charts; scripts remain local.
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    return response

class Analysis(BaseModel):
    project:str=Field(min_length=1,max_length=4096)
    scope:str=Field(default='.',max_length=4096)
    trust_project:bool=False
    workers:int=Field(default=2,ge=1,le=8)
    timeout:int=Field(default=15,ge=1,le=300)
    max_mutants:int=Field(default=100,ge=1,le=1000)
    changed_from:str|None=Field(default=None,max_length=256)
    min_score:float|None=Field(default=None,ge=0,le=100)
    turbo:bool=False
    reuse_cache:bool=False

class ProjectInspection(BaseModel):
    project:str=Field(min_length=1,max_length=4096)
    scope:str=Field(default='.',max_length=4096)

@app.post('/api/v1/projects/inspect')
def inspect(payload:ProjectInspection):
    try: return inspect_project(payload.project,payload.scope)
    except (ValueError,OSError) as exc: raise HTTPException(400,str(exc))

@app.get('/')
def index(): return FileResponse(WEB/'index.html')
@app.get('/assets/{name}')
def assets(name:str):
    if name not in {'app.js','style.css','logo.svg','brand-mark.png','brand-original.png','labs.js','anybody.woff2','plex-sans-400.woff2','plex-sans-600.woff2','plex-mono-400.woff2','git.js','git.css','repair.js','repair.css','turbo.js','turbo.css','arena.js','arena.css','refinement.css'}: raise HTTPException(404)
    return FileResponse(WEB/name)
@app.get('/api/v1/health')
def health(): return {'status':'ok','mode':'trusted-local-only'}
@app.post('/api/v1/analyses',status_code=202)
def create(payload:Analysis):
    if payload.reuse_cache and not payload.turbo: raise HTTPException(400,'Cache reuse requires Turbo mode.')
    if payload.turbo and payload.min_score is not None: raise HTTPException(400,'Use standard mode for quality gates.')
    if not payload.trust_project: raise HTTPException(400,'Only execute code you trust; explicit consent is required.')
    if not Path(payload.project).expanduser().is_dir(): raise HTTPException(400,'Project directory not found on this computer.')
    try: info=gi.repository(payload.project,payload.changed_from,payload.scope) if payload.changed_from is not None else None
    except (ValueError,OSError) as exc: raise HTTPException(400,str(exc))
    with LOCK:
        if any(j['status']=='running' for j in list(JOBS.values())+list(LAB_JOBS.values())): raise HTTPException(409,'An analysis is already running.')
        prune_jobs()
        ident=str(uuid.uuid4()); cancel=threading.Event(); job={'id':ident,'status':'running','stage':'queued','done':0,'total':0,'started':time.time(),'project':Path(payload.project).name,'cancel':cancel}; JOBS[ident]=job
    def progress(**data):
        with LOCK: job.update(data)
    def work():
        try:
            report=analyze(payload.project,source_files=info['files'] if info else None,scope=payload.scope,workers=payload.workers,timeout=payload.timeout,max_mutants=payload.max_mutants,cancel=cancel,progress=progress,turbo=payload.turbo,reuse_cache=payload.reuse_cache); report.update(id=ident,created_at=job['started'],project_path=str(Path(payload.project).expanduser().resolve()))
            if info: report['git']=info; report['configuration']['git_base']=info['merge_base']
            if payload.min_score is not None: report['quality_gate']=gi.gate(report,payload.min_score)
            store(report,HISTORY)
            with LOCK: job.update(status=report['status'],report=report,stage='finished')
        except Exception as exc:
            with LOCK: job.update(status='error',error=str(exc),stage='finished')
    threading.Thread(target=work,daemon=True).start(); return {'id':ident}

def valid_id(ident):
    try: return str(uuid.UUID(ident))==ident
    except ValueError: return False
@app.get('/api/v1/active')
def active_job():
    with LOCK:
        return next(({k:v for k,v in j.items() if k!='cancel'} for j in JOBS.values() if j['status']=='running'), None)

def read_stored_report(path, ident):
    def reject_constant(value):
        raise ValueError('Non-finite JSON value')
    report = json.loads(path.read_text(encoding='utf-8'), parse_constant=reject_constant)
    if (not isinstance(report, dict) or report.get('id') != ident
            or not isinstance(report.get('project'), str)
            or not isinstance(report.get('status'), str)
            or not isinstance(report.get('results'), list)
            or any(not isinstance(row, dict) or not isinstance(row.get('file'), str)
                   or not isinstance(row.get('status'), str) for row in report['results'])
            or not isinstance(report.get('counts', {}), dict)
            or any(type(value) is not int or value < 0 for value in report.get('counts', {}).values())):
        raise ValueError('Invalid report structure')
    for field in ('score', 'coverage', 'duration', 'created_at', 'eligible', 'omitted'):
        value = report.get(field)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError('Invalid numeric field')
    if any(not 0 <= report[k] <= 100 for k in ('score', 'coverage') if report.get(k) is not None):
        raise ValueError('Invalid percentage')
    return report

@app.get('/api/v1/analyses/{ident}')
def get(ident:str):
    if not valid_id(ident): raise HTTPException(404)
    with LOCK:
        if ident in JOBS: return {k:v for k,v in JOBS[ident].items() if k!='cancel'}
    path=HISTORY/(ident+'.json')
    if path.is_file() and not path.is_symlink():
        try:
            report=read_stored_report(path, ident)
        except (OSError,ValueError,UnicodeError,OverflowError,RecursionError): raise HTTPException(409,'Stored report is unreadable or invalid.')
        return {'id':ident,'status':report['status'],'report':report}
    raise HTTPException(404)
@app.post('/api/v1/analyses/{ident}/cancel')
def cancel(ident:str):
    with LOCK:
        if ident not in JOBS or JOBS[ident]['status']!='running': raise HTTPException(409,'No active run.')
        JOBS[ident]['cancel'].set()
    return {'cancellation_requested':True}
@app.get('/api/v1/analyses')
def history():
    reports=[]
    candidates=[]
    for path in HISTORY.glob('*.json'):
        try:
            if not path.is_symlink() and path.is_file() and valid_id(path.stem): candidates.append((path.stat().st_mtime,path))
        except OSError: continue
    for _,path in sorted(candidates,reverse=True)[:100]:
        try:
            r=read_stored_report(path, path.stem)
            reports.append({k:r.get(k) for k in ('id','project','status','score','coverage','duration','created_at','project_path','configuration','scoring_policy','git','quality_gate')})
        except (ValueError,OSError,OverflowError,RecursionError): continue
    return reports
@app.get('/api/v1/analyses/{ident}/insights')
def insights(ident:str):
    data=get(ident).get('report')
    if data is None: raise HTTPException(409,'Report is not available yet.')
    return {'files':report_insights(data)}

@app.get('/api/v1/analyses/{ident}/export')
def download(ident:str, format:str="json"):
    if not valid_id(ident): raise HTTPException(404)
    path=HISTORY/(ident+'.json')
    if not path.is_file() or path.is_symlink(): raise HTTPException(404)
    data=get(ident).get('report')
    if not data: raise HTTPException(409,'Report not available.')
    if format not in {'json','csv','html','pdf'}: raise HTTPException(400,'Unsupported report format')
    if format=='json': return FileResponse(path,filename=f'bluffcheck-{ident}.json',media_type='application/json')
    with tempfile.TemporaryDirectory() as d:
        out=export(data,Path(d)/('report.'+format),format)
        return Response(out.read_bytes(),media_type={'csv':'text/csv','html':'text/html','pdf':'application/pdf'}[format],headers={'Content-Disposition':f'attachment; filename=bluffcheck-{ident}.{format}'})


# Tools have their own job channel so normal analysis polling stays compatible.
from . import labs
LAB_JOBS={}

class LabRequest(BaseModel):
    kind: str
    project: str=Field(default='',max_length=4096)
    scope: str=Field(default='.',max_length=4096)
    source: str=Field(default='',max_length=30000)
    tests: str=Field(default='',max_length=30000)
    trust_project: bool=False
    repeats: int=Field(default=5,ge=2,le=15)
    timeout: int=Field(default=15,ge=1,le=120)
    max_mutants: int=Field(default=10,ge=1,le=50)

@app.get('/api/v1/analyses/{ident}/intelligence')
def intelligence(ident:str):
    r=get(ident).get('report')
    if r is None: raise HTTPException(409,'Report not available.')
    return labs.intelligence(r)

@app.post('/api/v1/labs/xray')
def graph(payload:ProjectInspection):
    try: return labs.xray(payload.project,payload.scope)
    except (ValueError,OSError) as exc: raise HTTPException(400,str(exc))

@app.post('/api/v1/labs/jobs',status_code=202)
def start_lab(payload:LabRequest):
    if payload.kind not in {'mirror','benchmark','flaky','playground','turbo'}: raise HTTPException(400,'Unknown lab')
    if not payload.trust_project: raise HTTPException(400,'Explicit trusted-code consent is required.')
    if payload.kind in {'benchmark','flaky','turbo'} and (not payload.project.strip() or not Path(payload.project).expanduser().is_dir()): raise HTTPException(400,'Choose an existing project folder.')
    if payload.kind=='playground' and (not payload.source.strip() or not payload.tests.strip()): raise HTTPException(400,'Enter both source code and tests.')
    with LOCK:
        if any(j['status']=='running' for j in list(JOBS.values())+list(LAB_JOBS.values())): raise HTTPException(409,'An analysis or lab is already running.')
        prune_jobs()
        ident=str(uuid.uuid4()); event=threading.Event(); job={'id':ident,'kind':payload.kind,'status':'running','stage':'queued','done':0,'total':0,'cancel':event};LAB_JOBS[ident]=job
    def progress(**kw):
        with LOCK: job.update(kw)
    def work():
        try:
            if payload.kind=='mirror': result=labs.mirror(payload.timeout,payload.max_mutants,event,progress)
            elif payload.kind=='playground': result=labs.playground(payload.source,payload.tests,payload.timeout,payload.max_mutants,event,progress)
            elif payload.kind=='flaky': result=labs.flaky(payload.project,payload.repeats,payload.timeout,event,progress)
            elif payload.kind=='turbo': result=turbo_tools.experiment(payload.project,payload.scope,payload.timeout,payload.max_mutants,event,progress)
            else: result=labs.benchmark(payload.project,payload.scope,payload.timeout,payload.max_mutants,event,progress)
            if payload.kind in {'mirror','playground'}:
                result.update(id=ident,created_at=time.time());store(result,HISTORY)
            with LOCK: job.update(status='cancelled' if event.is_set() else 'completed',result=result,stage='finished')
        except Exception as exc:
            with LOCK: job.update(status='error',error=str(exc),stage='finished')
    threading.Thread(target=work,daemon=True).start();return {'id':ident}

@app.get('/api/v1/labs/active')
def active_lab():
    with LOCK: return next(({k:v for k,v in j.items() if k!='cancel'} for j in LAB_JOBS.values() if j['status']=='running'),None)

@app.get('/api/v1/labs/jobs/{ident}')
def lab_job(ident:str):
    with LOCK:
        if ident not in LAB_JOBS: raise HTTPException(404)
        return {k:v for k,v in LAB_JOBS[ident].items() if k!='cancel'}

@app.post('/api/v1/labs/jobs/{ident}/cancel')
def cancel_lab(ident:str):
    with LOCK:
        if ident not in LAB_JOBS or LAB_JOBS[ident]['status']!='running': raise HTTPException(409,'No active lab.')
        LAB_JOBS[ident]['cancel'].set()
    return {'cancellation_requested':True}


class GitRequest(ProjectInspection):
    base:str|None=Field(default=None,max_length=256)
    trust_project:bool=False

class WorkflowRequest(BaseModel):
    slug:str=Field(min_length=3,max_length=200)
    commit:str=Field(min_length=40,max_length=40)
    threshold:int=Field(default=70,ge=0,le=100)
    max_mutants:int=Field(default=100,ge=1,le=1000)
    install:str='editable'

@app.post('/api/v1/git/inspect')
def git_inspect(payload:GitRequest):
    if not payload.trust_project: raise HTTPException(400,'Inspect only Git repositories you trust.')
    try: return gi.repository(payload.project,payload.base,payload.scope)
    except (ValueError,OSError) as exc: raise HTTPException(400,str(exc))

@app.post('/api/v1/git/workflow')
def git_workflow(payload:WorkflowRequest):
    try: return {'yaml':gi.workflow(payload.slug,payload.commit,payload.threshold,payload.max_mutants,payload.install)}
    except ValueError as exc: raise HTTPException(400,str(exc))

class PullRequestRequest(BaseModel):
    slug:str=Field(min_length=3,max_length=200)
    allow_network:bool=False

@app.post('/api/v1/git/pulls')
def git_pulls(payload:PullRequestRequest):
    if not payload.allow_network: raise HTTPException(400,'Explicit GitHub network request required.')
    try: return {'pulls':gi.pull_requests(payload.slug)}
    except (ValueError,OSError) as exc: raise HTTPException(400,str(exc))


# Zero / AutoFix shares the lab queue, cancellation and local-only guard.
from . import repair as repairs

class RepairRequest(BaseModel):
    report_id: str
    mutant_id: str=Field(min_length=1,max_length=64)
    project: str=Field(min_length=1,max_length=4096)
    trust_project: bool=False
    limit: int=Field(default=64,ge=1,le=128)
    timeout: int=Field(default=15,ge=1,le=120)

@app.post('/api/v1/repairs',status_code=202)
def start_repair(payload:RepairRequest):
    if not payload.trust_project: raise HTTPException(400,'Explicit trusted-code consent is required.')
    data=get(payload.report_id).get('report')
    if not data or data.get('status')!='completed' or not any(r.get('id')==payload.mutant_id and r.get('status')=='survived' for r in data.get('results',[])):
        raise HTTPException(400,'Select a surviving mutant from a completed report.')
    if not Path(payload.project).expanduser().is_dir(): raise HTTPException(400,'Choose an existing trusted project folder.')
    with LOCK:
        if any(j['status']=='running' for j in list(JOBS.values())+list(LAB_JOBS.values())): raise HTTPException(409,'An analysis or lab is already running.')
        prune_jobs()
        ident=str(uuid.uuid4());event=threading.Event();job={'id':ident,'kind':'repair','report_id':payload.report_id,'mutant_id':payload.mutant_id,'status':'running','stage':'queued','done':0,'total':5,'cancel':event};LAB_JOBS[ident]=job
    def progress(**kw):
        with LOCK: job.update(kw)
    def work():
        try:
            result=repairs.repair(payload.project,data,payload.mutant_id,limit=payload.limit,timeout=payload.timeout,cancel=event,progress=progress)
            with LOCK: job.update(status='cancelled' if event.is_set() else 'completed',result=result,stage='finished')
        except Exception as exc:
            with LOCK: job.update(status='error',error=str(exc),stage='finished')
    threading.Thread(target=work,daemon=True).start();return {'id':ident}


from . import turbo as turbo_tools

@app.get('/api/v1/analyses/{ident}/turbo-review')
def turbo_review(ident:str):
    report=get(ident).get('report')
    if not report or report.get('status')!='completed': raise HTTPException(409,'Choose a completed report.')
    return {'redundancy':turbo_tools.redundancy(report),'equivalence':turbo_tools.equivalent_review(report)}


# Arena uses the existing trusted-local lab queue and cancellation endpoints.
from . import arena

@app.post('/api/v1/arena/jobs', status_code=202)
def start_arena(payload: arena.ArenaRequest):
    try: arena.validate(payload)
    except ValueError as exc: raise HTTPException(400,str(exc))
    with LOCK:
        if any(j['status']=='running' for j in list(JOBS.values())+list(LAB_JOBS.values())): raise HTTPException(409,'An analysis or lab is already running.')
        prune_jobs()
        ident=str(uuid.uuid4());event=threading.Event();job={'id':ident,'kind':'arena','status':'running','stage':'queued','done':0,'total':len(payload.entrants)*payload.trials,'cancel':event};LAB_JOBS[ident]=job
    def progress(**kw):
        with LOCK: job.update(kw)
    def work():
        try:
            result=arena.compare(payload,event,progress)
            with LOCK: job.update(status=result['status'],result=result,stage='finished')
        except Exception as exc:
            with LOCK: job.update(status='error',error=str(exc),stage='finished')
    threading.Thread(target=work,daemon=True).start();return {'id':ident}
