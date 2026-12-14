import argparse
import json
from pathlib import Path
import sys
from .engine import analyze
from .reports import export, store
from . import git_integration as gi
from . import __version__


def main():
    parser=argparse.ArgumentParser(prog='bluffcheck',description="Don't trust tests. Test the tests.")
    parser.add_argument('--version',action='version',version=__version__)
    sub=parser.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run'); run.add_argument('project',nargs='?',default='.')
    run.add_argument('--path',default='.'); run.add_argument('--workers',type=int,default=2); run.add_argument('--timeout',type=int,default=15); run.add_argument('--max-mutants',type=int,default=100); run.add_argument('--ignore',action='append',default=[]); run.add_argument('--operator',action='append',choices=['arithmetic','comparison','boolean','constant','condition','return'],default=[]); run.add_argument('--min-score',type=float); run.add_argument('--output',default='.bluffcheck'); run.add_argument('--trust-project',action='store_true',help='Acknowledge local execution of project code'); run.add_argument('--json',action='store_true')
    run.add_argument('--changed-from',help='Select changed Python files since merge base with this ref'); run.add_argument('--summary',help='Write source-free Markdown quality gate summary')
    run.add_argument('--turbo',action='store_true',help='Prioritize coverage-linked tests and stop after a failure; feedback only'); run.add_argument('--reuse-cache',action='store_true',help='Opt in to cached resolved outcomes for deterministic projects')
    turbo_cmd=sub.add_parser('turbo-lab'); turbo_cmd.add_argument('project'); turbo_cmd.add_argument('--path',default='.'); turbo_cmd.add_argument('--timeout',type=int,default=30); turbo_cmd.add_argument('--max-mutants',type=int,default=10); turbo_cmd.add_argument('--trust-project',action='store_true')
    ar=sub.add_parser('arena'); ar.add_argument('manifest'); ar.add_argument('--trust-project',action='store_true'); ar.add_argument('--allow-local-model',action='store_true'); ar.add_argument('--execute-generated',action='store_true'); ar.add_argument('--output');
    git=sub.add_parser('git-info'); git.add_argument('project',nargs='?',default='.'); git.add_argument('--base'); git.add_argument('--path',default='.')
    rep=sub.add_parser('report'); rep.add_argument('report'); rep.add_argument('--format',choices=['json','csv','html','pdf'],default='html'); rep.add_argument('--output')
    hist=sub.add_parser('history'); hist.add_argument('--directory',default='.bluffcheck')
    web=sub.add_parser('web'); web.add_argument('--port',type=int,default=8765); web.add_argument('--open',action='store_true',help='Open the local dashboard after the server starts')
    args=parser.parse_args()
    try:
        if args.command=='run':
            if args.reuse_cache and not args.turbo: parser.error('--reuse-cache requires --turbo')
            if args.turbo and args.min_score is not None: parser.error('Use standard mode for quality gates.')
            if not args.trust_project: parser.error('Use --trust-project only for code you trust. Tests run with your local permissions.')
            if args.min_score is not None and not 0<=args.min_score<=100: parser.error('Minimum score must be 0–100.')
            def progress(**x):
                if not args.json: print(f"\r{x['stage']}: {x['done']}/{x['total']}   ",end='',file=sys.stderr,flush=True)
            info=gi.repository(args.project,args.changed_from,args.path) if args.changed_from else None
            if args.summary and args.min_score is None: parser.error('--summary requires --min-score')
            report=analyze(args.project,source_files=info['files'] if info else None,scope=args.path,workers=args.workers,timeout=args.timeout,max_mutants=args.max_mutants,ignore=args.ignore,operators=args.operator,progress=progress,turbo=args.turbo,reuse_cache=args.reuse_cache)
            if info: report['git']=info; report['configuration']['git_base']=info['merge_base']
            if args.min_score is not None: report['quality_gate']=gi.gate(report,args.min_score)
            if args.summary: Path(args.summary).write_text(gi.summary(report,args.min_score),encoding='utf-8')
            path=store(report,args.output)
            if args.json: print(json.dumps(report))
            else: print(f'\nBLUFFCHECK · {report["status"]}\nMutation score: {report["score"]}%\nCoverage: {report["coverage"]}%\nCounts: {report["counts"]}\nReport: {path}')
            if report['status']!='completed': return 2
            if args.min_score is not None and not report['quality_gate']['passed']: return 3
        elif args.command=='turbo-lab':
            from .turbo import experiment
            from threading import Event
            if not args.trust_project: parser.error('Use --trust-project only for trusted local code.')
            if not 1<=args.max_mutants<=50 or not 1<=args.timeout<=120: parser.error('Lab limit: 1–50 mutants; 1–120 seconds.')
            print(json.dumps(experiment(args.project,args.path,args.timeout,args.max_mutants,Event(),lambda **kw:None),indent=2))
        elif args.command=='arena':
            from .arena import ArenaRequest, compare
            from threading import Event
            if not args.trust_project: parser.error('Explicit --trust-project required for Arena.')
            path=Path(args.manifest)
            if path.stat().st_size>1024*1024: raise ValueError('Arena manifest exceeds 1 MiB.')
            data=json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(data,dict): raise ValueError('Arena manifest must be a JSON object.')
            data.update(trust_project=True,allow_local_model=args.allow_local_model,execute_generated=args.execute_generated)
            event=Event()
            try: result=compare(ArenaRequest(**data),event)
            except KeyboardInterrupt: event.set(); return 130
            text=json.dumps(result,indent=2,ensure_ascii=False)
            if args.output: Path(args.output).write_text(text,encoding='utf-8'); print(args.output)
            else: print(text)
            if result['status']!='completed': return 2
        elif args.command=='git-info': print(json.dumps(gi.repository(args.project,args.base,args.path),indent=2))
        elif args.command=='report':
            data=json.loads(Path(args.report).read_text(encoding='utf-8')); print(export(data,args.output or f'bluffcheck-report.{args.format}',args.format))
        elif args.command=='history':
            for path in sorted(Path(args.directory).glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
                data=json.loads(path.read_text(encoding='utf-8')); print(path.name,data['project'],data['status'],data['score'])
        elif args.command=='web':
            import uvicorn
            if not 1<=args.port<=65535: parser.error('Port must be 1–65535.')
            if args.open:
                import webbrowser
                import threading
                class BrowserServer(uvicorn.Server):
                    async def startup(self, sockets=None):
                        await super().startup(sockets=sockets)
                        if self.started:
                            threading.Thread(target=webbrowser.open,args=(f'http://127.0.0.1:{args.port}/',),daemon=True).start()
                BrowserServer(uvicorn.Config('bluffcheck.api:app',host='127.0.0.1',port=args.port,proxy_headers=False)).run()
            else:
                uvicorn.run('bluffcheck.api:app',host='127.0.0.1',port=args.port,proxy_headers=False)
        return 0
    except (ValueError,OSError) as exc: print(f'Error: {exc}',file=sys.stderr); return 2
    except KeyboardInterrupt: return 130

if __name__=='__main__': raise SystemExit(main())
