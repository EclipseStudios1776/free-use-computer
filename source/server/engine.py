"""Lazy workflows, project indexing and explicitly scoped orchestration."""
import base64, collections, hashlib, io, json, os, re, shutil, subprocess, tempfile, time, uuid
from pathlib import Path
import bridge as b
import workspace, catalog
from advanced import S,N,O, bounded_json
# Own registry, so advanced remains independently testable.
TOOLS={}
def tool(name,description,props,required=(),read=True):
    def wrap(fn): TOOLS[name]=(description,O(props,required),read,fn); return fn
    return wrap

MAPS={}; ROLES={}; ACTIVE=None
@tool('projects_list','List locally approved workspace IDs and paths; no global disk scan',{})
def projects(root,c,a):
    return {'active':c['project_id'],'projects':[{'id':k,'path':v['path']} for k,v in workspace.roots(c).items()]}

def index(root):
    start=time.monotonic(); entries,more=b.files(root,root,5000)
    ext=collections.Counter(Path(x['path']).suffix.casefold() or '(none)' for x in entries)
    directories=collections.Counter(x['path'].split('/')[0] for x in entries if '/' in x['path'])
    names={'readme.md','readme','package.json','pyproject.toml','requirements.txt','cargo.toml','cargo.lock','go.mod','cmakelists.txt','makefile','dockerfile','compose.yaml','pom.xml','build.gradle','build.gradle.kts','pubspec.yaml','project.godot','tsconfig.json','package.swift'}
    manifests=[x['path'] for x in entries if Path(x['path']).name.casefold() in names or Path(x['path']).suffix.casefold() in {'.sln','.csproj','.uproject'}]
    tests=[x['path'] for x in entries if re.search(r'(^|/)(tests?|specs?)(/|$)|(^|/)(test_|.*_test\.|.*\.test\.|.*\.spec\.)',x['path'],re.I)]
    return {'root':str(root),'files_scanned':len(entries),'truncated':more,'extensions':dict(ext.most_common(40)),'directories':dict(directories.most_common(40)),'manifests':manifests[:80],'test_paths':tests[:80],'elapsed_ms':round((time.monotonic()-start)*1000),'entries':entries}

def getmap(root,c,refresh=False):
    key=str(root)
    if refresh or key not in MAPS:
        if len(MAPS)>=10 and key not in MAPS: MAPS.pop(next(iter(MAPS)))
        MAPS[key]=index(root)
    return MAPS[key]
@tool('project_map','Create or read a bounded project map (refresh=1 rescans); no code execution',{'refresh':N(0,1,0)})
def project_map(root,c,a):
    m=getmap(root,c,bool(a.get('refresh',0))); return bounded_json({k:v for k,v in m.items() if k!='entries'})
@tool('project_select','Select one locally registered project by ID; build its map',{'id':S()},['id'],False)
def select(root,c,a):
    global ACTIVE
    p,cc=workspace.resolve(c,a['id']); m=getmap(p,cc,True); ACTIVE=a['id']; return {'active':ACTIVE,'files_scanned':m['files_scanned'],'truncated':m['truncated'],'manifests':m['manifests'][:30]}
@tool('project_find','Search indexed file paths, with pagination; refresh map after external edits',{'query':S(),'offset':N(0,5000,0),'limit':N(1,100,30)},['query'])
def find(root,c,a):
    m=getmap(root,c); q=a['query'].casefold(); items=[x for x in m['entries'] if q in x['path'].casefold()]; off=a.get('offset',0); lim=a.get('limit',30); return {'matches':items[off:off+lim],'total':len(items),'next_offset':off+lim if off+lim<len(items) else None,'index_truncated':m['truncated']}
@tool('catalog_search','Find IDs in the 1500 on-demand workflow cards; query empty for first page',{'query':S(),'offset':N(0,1500,0),'limit':N(1,60,30)})
def catalog_search(root,c,a): return catalog.page(a.get('query',''),a.get('offset',0),a.get('limit',30))
@tool('catalog_load','Load exactly one workflow card by ID; does not execute commands',{'id':S()},['id'])
def catalog_load(root,c,a):
    if a['id'] not in catalog.INDEX: raise ValueError('Unknown workflow ID')
    return catalog.get(a['id'])

MODES={
'/goal':'Define measurable goal, scope, acceptance criteria and checkpoints; work only within current turn/host capabilities.',
'/plan':'Inspect project map, identify dependencies, create ordered tasks and validation plan.',
'/build':'Find locally configured build task, ask approval, execute and report exit code.',
'/test':'Locate tests and run approved configured test task; report actual output and skipped checks.',
'/debug':'Reproduce failure, read relevant logs, isolate cause, propose minimal fix and regression test.',
'/review':'Inspect diff and source, prioritize reproducible defects and test gaps.',
'/fix':'Find root cause, preview diff, request approved write, run configured test.',
'/refactor':'Identify narrow behavior-preserving changes, preview diff and verify regression tests.',
'/audit':'Review trust boundaries and dependencies without retrieving secrets.',
'/map':'Refresh project map and show entrypoints, manifests and tests.',
'/ui':'Use semantic observation of approved foreground window; use screenshots only with approval.',
'/git':'Review Git state, or clone explicitly approved public GitHub repository.',
'/bench':'Define measurement, use configured benchmark task and report actual metrics.',
'/agents':'Create up to 10 role records; the current model handles their tasks, no extra inference.',
'/status':'Summarize current project, role tasks, completed tests and unresolved blockers.'}
@tool('workflow_mode','Get the guide for one of 15 slash-style workflow commands, or list them',{'command':S()})
def mode(root,c,a):
    cmd=a.get('command','');
    if not cmd: return {'commands':MODES}
    if cmd not in MODES: raise ValueError('Unknown mode')
    return {'command':cmd,'guide':MODES[cmd],'autonomous_inference':False,'project':c['project_id']}
@tool('role_create','Create a task/role record for the current model (not a separate model)',{'name':S(),'goal':S(),'instructions':S(),'policy':S()},['name','goal','instructions'],False)
def role_create(root,c,a):
    if len(ROLES)>=10: raise ValueError('At most ten role records per server session')
    if not a['name'].strip() or len(a['name'])>80 or not a['goal'].strip() or len(a['goal'])>2000 or len(a['instructions'])>4000 or len(a.get('policy',''))>1000: raise ValueError('Role field limit')
    id=uuid.uuid4().hex[:12]; ROLES[id]={'id':id,'name':a['name'],'goal':a['goal'],'instructions':a['instructions'],'policy':a.get('policy',''),'project':c['project_id'],'state':'queued','log':[]}; return {'id':id,'state':'queued','executes_independently':False}
@tool('role_list','List role tasks and status, without full logs',{})
def role_list(root,c,a): return {'roles':[{k:v for k,v in r.items() if k not in ('log','instructions','policy')} for r in ROLES.values()]}
@tool('role_read','Read one role and its bounded task log',{'id':S()},['id'])
def role_read(root,c,a):
    if a['id'] not in ROLES: raise ValueError('Unknown role')
    return ROLES[a['id']]
@tool('role_update','Update a role state and append a short evidence log; no independent execution',{'id':S(),'state':S(),'log':S()},['id','state','log'],False)
def role_update(root,c,a):
    if a['id'] not in ROLES or a['state'] not in {'queued','running','done','blocked','failed'} or len(a['log'])>1000: raise ValueError('Invalid role update')
    r=ROLES[a['id']]; r['state']=a['state']; r['log']=(r['log']+[a['log']])[-10:]; return {'id':a['id'],'state':r['state']}
@tool('role_remove','Remove a completed role record from this session',{'id':S()},['id'],False)
def role_remove(root,c,a):
    if a['id'] not in ROLES or ROLES[a['id']]['state'] not in {'done','failed','blocked'}: raise ValueError('Finish or block the role before removing')
    del ROLES[a['id']]; return {'removed':True}

@tool('read_project_image','Send one explicitly approved PNG/JPEG/WebP from the selected project as MCP image content, subject to host quotas',{'path':S()},['path'],False)
def image(root,c,a):
    from PIL import Image
    p=b.path(a['path'],root)
    if p.suffix.lower() not in {'.jpg','.jpeg','.png','.webp'} or not p.is_file() or p.stat().st_size>15_000_000: raise ValueError('Image format or size unsupported')
    b.approve('Read project image',f'Send image to this chat?\n{p}')
    p=b.path(a['path'],root)
    with Image.open(p) as im:
        if im.width*im.height>20_000_000: raise ValueError('Pixel budget exceeded')
        im.thumbnail((1280,1280)); out=io.BytesIO(); im.convert('RGB').save(out,'JPEG',quality=75); data=base64.b64encode(out.getvalue()).decode('ascii')
    if len(data)>1_800_000: raise ValueError('Image exceeds tool payload budget')
    return [{'type':'image','data':data,'mimeType':'image/jpeg'}]

@tool('copy_project_file','Copy a permitted project file within the same project, without overwriting, after local approval',{'source':S(),'destination':S()},['source','destination'],False)
def copy(root,c,a):
    src=b.path(a['source'],root); dst=b.path(a['destination'],root,False)
    if not src.is_file() or src.stat().st_size>64*1024*1024 or dst.exists() or not dst.parent.is_dir(): raise ValueError('Invalid source/destination or size')
    b.approve('Copy project file',f'{src}\nTo: {dst}')
    src=b.path(a['source'],root); dst=b.path(a['destination'],root,False)
    if not src.is_file() or src.stat().st_size>64*1024*1024: raise ValueError('Source changed')
    with src.open('rb') as f, dst.open('xb') as out: shutil.copyfileobj(f,out,1024*1024)
    MAPS.pop(str(root),None); return {'destination':a['destination'],'bytes':dst.stat().st_size}

@tool('sandbox_python','Run approved bounded Python snippet in a locally configured Docker image, no network or project mount',{'code':S(),'timeout':N(1,60,15)},['code'],False)
def sandbox(root,c,a):
    code=a['code']; image=c.get('sandbox_image','')
    if len(code.encode())>12000 or not code.strip(): raise ValueError('Code budget exceeded')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:@-]{0,180}',image) or image.startswith('-'): raise ValueError('Configure sandbox_image locally; must already exist')
    exe=shutil.which('docker')
    if not exe: raise RuntimeError('Docker not available; no host fallback')
    b.approve('Docker sandbox',f'Run this Python in local image {image} with network disabled and no mounts?\n{code}')
    name='fcu-'+uuid.uuid4().hex
    args=[exe,'run','--rm','--name',name,'--pull','never','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64','--memory','256m','--cpus','1','--user','65534:65534','--tmpfs','/tmp:rw,noexec,nosuid,size=32m','--log-driver','none','--entrypoint','python',image,'-I','-B','-c',code]
    import threading
    proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,shell=False)
    tail=bytearray(); total=0
    def drain():
        nonlocal total
        with proc.stdout as stream:
            while True:
                chunk=stream.read(4096)
                if not chunk: break
                total+=len(chunk); tail.extend(chunk)
                if len(tail)>16000: del tail[:-16000]
    reader=threading.Thread(target=drain,daemon=True); reader.start(); timed=False; cleanup_error=None
    try: exitcode=proc.wait(timeout=a.get('timeout',15))
    except subprocess.TimeoutExpired:
        timed=True; proc.kill(); proc.wait(); exitcode=None
    finally:
        if timed:
            try:
                cleanup=subprocess.run([exe,'rm','-f',name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)
                if cleanup.returncode!=0: cleanup_error='Docker rm returned nonzero; verify container stopped locally'
            except (OSError,subprocess.TimeoutExpired): cleanup_error='Could not verify container cleanup locally'
    reader.join(timeout=3)
    if reader.is_alive(): raise RuntimeError('Output stream did not close; inspect Docker locally')
    return {'exit_code':exitcode,'timed_out':timed,'output':tail.decode('utf8','replace'),'truncated':total>16000,'cleanup_warning':cleanup_error}
