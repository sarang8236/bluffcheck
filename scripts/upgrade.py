"""Apply a reviewed release into an existing install, without moving its venv."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
from datetime import datetime

ROOT=Path(__file__).resolve().parents[1]

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def path_under(root, name):
    rel=PurePosixPath(name)
    if not rel.parts or rel.is_absolute() or '\\' in name or any(x in ('..','.git','.venv','.bluffcheck','.env') for x in rel.parts) or ':' in name:
        raise ValueError('Unsafe release path: '+name)
    p=root.joinpath(*rel.parts)
    for candidate in [p,*p.parents]:
        if candidate==root: break
        if candidate.is_symlink() or getattr(candidate,'is_junction',lambda:False)(): raise ValueError('Linked upgrade path: '+str(candidate))
    if not p.resolve().is_relative_to(root): raise ValueError('Path escapes installation.')
    return p

def copy_atomic(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f: tmp=Path(f.name)
    try: shutil.copy2(src,tmp); tmp.replace(dst)
    finally: tmp.unlink(missing_ok=True)

def apply(source,target):
    source=Path(source).resolve();target=Path(target).resolve()
    if source==target or target.is_relative_to(source) or source.is_relative_to(target): raise ValueError('Extract the new release separately, outside the target installation.')
    if not (target/'pyproject.toml').is_file() or not (target/'bluffcheck'/'engine.py').is_file(): raise ValueError('Target is not an existing BluffCheck project root.')
    manifest=json.loads((source/'RELEASE_MANIFEST.json').read_text(encoding='utf-8'))
    entries=[]
    for name,expected in manifest['files'].items():
        src=path_under(source,name);dst=path_under(target,name)
        if not src.is_file() or digest(src)!=expected: raise ValueError('Release file checksum mismatch: '+name)
        if dst.exists() and not dst.is_file(): raise ValueError('Target path is not a file: '+name)
        entries.append({'path':name,'old':digest(dst) if dst.exists() else None,'new':expected})
    # The manifest cannot hash itself, but the current installation should carry
    # the new manifest too. Back it up and restore it just like managed files.
    name='RELEASE_MANIFEST.json'
    if name in manifest['files']: raise ValueError('Manifest cannot contain itself.')
    src=path_under(source,name);dst=path_under(target,name)
    if dst.exists() and not dst.is_file(): raise ValueError('Target manifest is not a file.')
    entries.append({'path':name,'old':digest(dst) if dst.exists() else None,'new':digest(src)})
    backup=Path(tempfile.mkdtemp(prefix=target.name+'-upgrade-backup-',dir=target.parent))
    # Save all original files before changing anything.
    for item in entries:
        if item['old'] is not None: copy_atomic(path_under(target,item['path']),path_under(backup,item['path']))
    (backup/'rollback.json').write_text(json.dumps({'target':str(target),'entries':entries},indent=2),encoding='utf-8')
    changed=[]
    try:
        for item in entries:
            changed.append(item);copy_atomic(path_under(source,item['path']),path_under(target,item['path']))
    except Exception:
        for item in reversed(changed):
            dst=path_under(target,item['path'])
            if item['old'] is None: dst.unlink(missing_ok=True)
            else: copy_atomic(path_under(backup,item['path']),dst)
        raise
    return backup

def rollback(backup):
    backup=Path(backup).resolve();data=json.loads((backup/'rollback.json').read_text(encoding='utf-8'));target=Path(data['target']).resolve()
    for item in data['entries']:
        dst=path_under(target,item['path'])
        if not dst.is_file() or digest(dst)!=item['new']: raise ValueError('File changed after upgrade; refusing rollback: '+item['path'])
        if item['old'] is not None and digest(path_under(backup,item['path']))!=item['old']: raise ValueError('Backup checksum mismatch.')
    for item in data['entries']:
        dst=path_under(target,item['path'])
        if item['old'] is None: dst.unlink()
        else: copy_atomic(path_under(backup,item['path']),dst)
    return target

def main():
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--target');group.add_argument('--rollback');parser.add_argument('--apply',action='store_true',help='Confirm overwriting release-managed files after stopping the server')
    args=parser.parse_args()
    if not args.apply: parser.error('Stop BluffCheck, review UPGRADE.md and pass --apply to confirm.')
    try:
        if args.target: print('Backup saved to:',apply(ROOT,args.target))
        else: print('Restored source files in:',rollback(args.rollback))
        print('Run Setup BluffCheck.cmd in the target folder to reconcile dependencies using the existing .venv.')
    except (ValueError,OSError,KeyError) as e: parser.exit(1,f'Upgrade failed: {e}\n')
if __name__=='__main__': main()
