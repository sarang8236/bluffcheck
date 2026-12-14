import csv
import html
import json
from pathlib import Path
import uuid
import tempfile


def store(report, directory):
    directory = Path(directory); directory.mkdir(parents=True, exist_ok=True)
    ident = report.setdefault('id',str(uuid.uuid4()))
    if not isinstance(ident,str) or str(uuid.UUID(ident)) != ident: raise ValueError('Invalid report ID.')
    path = directory / (ident + '.json')
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=directory,delete=False) as handle:
        tmp=Path(handle.name)
        try: json.dump(report,handle,indent=2,allow_nan=False)
        except Exception:
            handle.close(); tmp.unlink(missing_ok=True); raise
    try: tmp.replace(path)
    finally: tmp.unlink(missing_ok=True)
    return path


def export(report, path, fmt):
    path=Path(path)
    if fmt=='json': path.write_text(json.dumps(report,indent=2),encoding='utf-8')
    elif fmt=='csv':
        fields=['id','file','line','function','operator','status','original','replacement']
        with path.open('w',encoding='utf-8',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore'); writer.writeheader()
            for row in report['results']:
                writer.writerow({k: ("'"+v if isinstance(v,str) and (v.startswith(('\t','\r','\n')) or v.lstrip().startswith(('=','+','-','@'))) else v) for k,v in row.items() if k in fields})
    elif fmt=='html':
        e=lambda x: html.escape(str(x)); rows=''.join('<tr>'+''.join(f'<td>{e(r.get(k,""))}</td>' for k in ['file','line','status','operator','original','replacement'])+'</tr>' for r in report['results'])
        path.write_text(f'<!doctype html><meta charset="utf-8"><title>BluffCheck report</title><style>body{{font:16px system-ui;margin:3rem;background:#fafafa;color:#222}}td,th{{padding:10px;border-bottom:1px solid #ddd;text-align:left}}table{{width:100%;border-collapse:collapse}}</style><h1>BluffCheck / {e(report["project"])}</h1><p>Status: {e(report["status"])} · Score: {e(report["score"])} · Coverage: {e(report["coverage"])}</p><p>Eligible: {e(report["eligible"])} · Counts: {e(report["counts"])} · Omitted: {e(report.get("omitted",0))}</p><table><tr><th>File</th><th>Line</th><th>Status</th><th>Operator</th><th>Original</th><th>Mutation</th></tr>{rows}</table><p>Mutation score is not a proof of correctness.</p>',encoding='utf-8')
    elif fmt=='pdf':
        from .pdf_report import write_pdf
        write_pdf(report,path)
    else: raise ValueError('Unsupported format')
    return path
