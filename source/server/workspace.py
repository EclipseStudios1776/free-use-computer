"""Locally registered projects; no model-controlled expansion of filesystem scope."""
import json, os, re, tempfile
from pathlib import Path
from contextvars import ContextVar
CURRENT=ContextVar('fcu_project',default=None)

def roots(v):
    data=v.get('projects') or {'default':{'path':v['workspace'],'tasks':v.get('tasks',{}),'ui_executables':v.get('ui_executables',[])}}
    if not isinstance(data,dict) or not 1<=len(data)<=10: raise ValueError('Configure 1–10 projects locally')
    return data

def checked(p):
    p=Path(p).resolve(strict=True)
    if not p.is_dir() or p==Path(p.anchor) or p==Path.home().resolve() or p in Path.home().resolve().parents: raise ValueError('Choose a specific project directory')
    return p

def resolve(v, name=None):
    d=roots(v); name=name or CURRENT.get() or v.get('active_project') or next(iter(d))
    if name not in d: raise ValueError('Unknown project ID; register locally first')
    entry=d[name]; p=checked(entry['path']); return p,{**v,'workspace':str(p),'tasks':entry.get('tasks',{}),'ui_executables':entry.get('ui_executables',[]),'sandbox_image':entry.get('sandbox_image',''),'project_id':name}

def save(config,v):
    config.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=config.parent,prefix='.fcu-config-')
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f: json.dump(v,f,indent=2)
        os.replace(tmp,config)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def add(config,name,folder):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',name): raise ValueError('Invalid project ID')
    p=checked(folder); v=json.loads(config.read_text(encoding='utf8')) if config.exists() else {}
    d=dict(roots(v)) if v else {}
    if name not in d and len(d)>=10: raise ValueError('10 project limit')
    if name in d and checked(d[name]['path'])!=p: raise ValueError('ID already exists; use a different ID')
    d.setdefault(name,{'path':str(p),'tasks':{},'ui_executables':[]}); v.update(projects=d,active_project=name,workspace=str(p)); save(config,v); return v
