"""Bounded, local stdio MCP server. No network listener or background capture."""
import base64, hashlib, json, os, subprocess, sys, tempfile, time
from pathlib import Path
CONFIG = Path.home()/'.free-computer-use'/'config.json'
MAX_TEXT = 24000
SKIP = {'.git','.svn','node_modules','.venv','venv','__pycache__','dist','build','.ssh','.aws','.gnupg'}
SECRET = {'.env','.npmrc','.pypirc','id_rsa','id_ed25519','credentials','credentials.json','secrets.json','token.json'}
TEXT_EXT = {'.py','.js','.ts','.tsx','.jsx','.json','.toml','.yaml','.yml','.md','.txt','.rs','.cpp','.c','.h','.hpp','.cu','.cs','.java','.html','.css','.xml','.ini','.cfg','.ps1','.sh','.sql','.go','.rb','.php','.vue','.svelte','.cmake','.log','.gitignore','.editorconfig'}

def config():
    v = json.loads(CONFIG.read_text(encoding='utf-8'))
    import workspace
    return workspace.resolve(v)

def allowed(p):
    for s in p.parts:
        n=s.casefold()
        if n in SKIP or n in SECRET or n.startswith('.env.') or n.endswith(('.pem','.key','.pfx','.p12')): return False
    return True

def path(rel, root, must=True):
    p = Path(rel)
    if p.is_absolute() or p.drive or ':' in rel or '..' in p.parts or not allowed(p): raise ValueError('Path is outside permitted project scope')
    target = (root/p).resolve(strict=must)
    if not target.is_relative_to(root) or not allowed(target.relative_to(root)): raise ValueError('Path escapes permitted scope')
    return target

def approve(title, msg):
    if os.name != 'nt': raise RuntimeError('Interactive approval requires Windows')
    import ctypes
    # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2 | MB_SETFOREGROUND
    if ctypes.windll.user32.MessageBoxW(None, msg, 'free-computer-use: '+title, 0x00010134) != 6: raise PermissionError('Local approval denied')

def files(root, folder, cap=500):
    out=[]
    for current, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = sorted(d for d in dirs if allowed(Path(d)) and not (Path(current)/d).is_symlink())
        for name in sorted(names):
            p=Path(current)/name
            if p.is_symlink() or not allowed(p.relative_to(root)): continue
            try:
                p=path(str(p.relative_to(root)), root)
                if not p.is_file(): continue
                out.append({'path':p.relative_to(root).as_posix(),'size':p.stat().st_size})
            except (OSError,ValueError): continue
            if len(out)>=cap: return out, True
    return out, False

def is_text(p): return p.suffix.casefold() in TEXT_EXT or p.name in ('Dockerfile','Makefile','LICENSE','README')

def read_lines(p,start,count):
    if not is_text(p): raise ValueError('Only supported text/code files')
    result=[]; used=0; more=False
    with p.open('r',encoding='utf-8',errors='replace') as f:
        for i,line in enumerate(f,1):
            if i<start: continue
            if len(result)>=count or used+len(line)>MAX_TEXT:
                more=True; break
            result.append(line.rstrip('\n')); used+=len(line)
    return {'start':start,'lines':result,'next_line':start+len(result) if more and result else None,'truncated':more}

def status():
    try:
        root,c=config(); return {'configured':True,'workspace':str(root),'tasks':list(c.get('tasks',{})),'platform':sys.platform,'project_id':c['project_id']}
    except (OSError,ValueError,KeyError) as e: return {'configured':False,'message':'Run server/setup.py locally to select a workspace','detail':str(e)}

def run_task(root,c,name):
    argv=c.get('tasks',{}).get(name)
    if not isinstance(argv,list) or not argv or not all(isinstance(x,str) for x in argv): raise ValueError('Task is not locally configured')
    approve('Run task', f'Project: {root}\nTask: {name}\nCommand: {subprocess.list2cmdline(argv)}\nRun with your normal user permissions?')
    # No shell interpolation or model-supplied command arguments.
    with tempfile.TemporaryFile() as output:
        proc=subprocess.Popen(argv,cwd=root,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,shell=False)
        try: code=proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill(); proc.wait(); code=None
        size=output.tell(); output.seek(max(0,size-MAX_TEXT)); content=output.read().decode('utf-8',errors='replace')
    return {'exit_code':code,'timed_out':code is None,'output_tail':content,'truncated':size>MAX_TEXT}

def obj(props,req=()): return {'type':'object','properties':props,'required':list(req),'additionalProperties':False}
def s(): return {'type':'string'}
def n(lo,hi,default): return {'type':'integer','minimum':lo,'maximum':hi,'default':default}
TOOLS={
 'status':('Check local configuration',obj({}),True),
 'list_files':('List files in selected project, bounded',obj({'folder':s(),'limit':n(1,500,100)}),True),
 'read_text':('Read relevant lines from a source file',obj({'path':s(),'start':n(1,1000000,1),'count':n(1,500,150)},['path']),True),
 'search_text':('Search literal text in project sources',obj({'query':s(),'folder':s()},['query']),True),
 'file_hash':('SHA-256 of one permitted project file up to 64 MiB',obj({'path':s()},['path']),True),
 'write_text':('Replace or create one text file with local approval',obj({'path':s(),'content':s(),'expected_sha256':s()},['path','content','expected_sha256']),False),
 'run_task':('Run a locally configured development task with local approval',obj({'name':s()},['name']),False),
 'screenshot':('Request one primary screen screenshot with local approval',obj({}),False),
}

# Share module identity when launched as a script.
if __name__ == '__main__': sys.modules['bridge'] = sys.modules[__name__]
import advanced
TOOLS.update({k:v[:3] for k,v in advanced.TOOLS.items()})
import engine, workspace
TOOLS.update({k:v[:3] for k,v in engine.TOOLS.items()})
TOOLS['screenshot']=('Capture one selected foreground window with local approval',obj({}),False)

def call(name,a):
    if not isinstance(a,dict): raise ValueError('Arguments must be an object')
    args=dict(a); project=args.pop('project',None)
    if project is not None and (not isinstance(project,str) or len(project)>40): raise ValueError('Invalid project ID')
    token=workspace.CURRENT.set(project or engine.ACTIVE)
    try:
        out=_call(name,args)
        if name in {'write_text','make_folder','clone_github'}:
            root,_=config(); engine.MAPS.pop(str(root),None)
        return out
    finally: workspace.CURRENT.reset(token)

def _call(name,a):
    if name not in TOOLS: raise ValueError('Unknown tool')
    schema=TOOLS[name][1]
    if set(a)-set(schema['properties']) or not set(schema['required'])<=set(a): raise ValueError('Invalid arguments')
    for k,v in a.items():
        spec=schema['properties'][k]
        if spec['type']=='string' and not isinstance(v,str): raise ValueError('Expected string')
        if spec['type']=='integer' and (type(v) is not int or not spec['minimum']<=v<=spec['maximum']): raise ValueError('Integer out of range')
    if name=='status': return status()
    root,c=config()
    if name=='list_files':
        data,truncated=files(root,path(a.get('folder','.'),root),a.get('limit',100)); return {'files':data,'truncated':truncated}
    if name=='read_text': return read_lines(path(a['path'],root),a.get('start',1),a.get('count',150))
    if name=='search_text':
        q=a['query']; hits=[]
        if not q or len(q)>200: raise ValueError('Query length must be 1–200')
        entries,truncated=files(root,path(a.get('folder','.'),root),500)
        for f in entries:
            p=path(f['path'],root)
            if not is_text(p) or f['size']>1_000_000: continue
            with p.open(encoding='utf-8',errors='replace') as stream:
                for i,line in enumerate(stream,1):
                    if q.casefold() in line.casefold(): hits.append({'path':f['path'],'line':i,'text':line[:300].rstrip()})
                    if len(hits)>=40: return {'hits':hits,'truncated':True}
        return {'hits':hits,'truncated':truncated,'scope':'first 500 files, text files <=1 MB'}
    if name=='file_hash':
        p=path(a['path'],root)
        if p.stat().st_size>64*1024*1024: raise ValueError('File exceeds hash budget')
        return {'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
    if name=='write_text':
        p=path(a['path'],root,False); data=a['content'].encode('utf-8')
        if not is_text(p) or len(data)>MAX_TEXT or not p.parent.is_dir(): raise ValueError('Only existing directories and bounded text files')
        def current():
            if not p.exists(): return 'NEW'
            if p.stat().st_size>MAX_TEXT: raise ValueError('Existing file exceeds write budget')
            return hashlib.sha256(p.read_bytes()).hexdigest()
        old=current()
        if old!=a['expected_sha256']: raise ValueError('File changed or incorrect hash; inspect again')
        approve('Write file',f'Path: {p}\nBytes: {len(data)}\nNew SHA-256: {hashlib.sha256(data).hexdigest()}\nApprove this file replacement?')
        if current()!=old or path(a['path'],root,False)!=p: raise ValueError('File changed after approval')
        fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.fcu-')
        try:
            with os.fdopen(fd,'wb') as f: f.write(data)
            os.replace(tmp,p)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)
        return {'path':a['path'],'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    if name=='run_task': return run_task(root,c,a['name'])
    if name=='screenshot': return advanced.capture(root,c,{'count':1})
    if name in advanced.TOOLS: return advanced.TOOLS[name][3](root,c,a)
    if name in engine.TOOLS: return engine.TOOLS[name][3](root,c,a)

def respond(m):
    method=m.get('method'); rid=m.get('id'); params=m.get('params') or {}
    if 'id' not in m: return None
    def result(x): return {'jsonrpc':'2.0','id':rid,'result':x}
    if method=='initialize':
        version=params.get('protocolVersion','2024-11-05')
        if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'): version='2025-11-25'
        return result({'protocolVersion':version,'capabilities':{'tools':{}},'serverInfo':{'name':'free-computer-use','version':'0.3.0'}})
    if method=='ping': return result({})
    if method=='tools/list': return result({'tools':[{'name':k,'description':v[0],'inputSchema':{**v[1],'properties':{**v[1]['properties'],'project':s()}},'annotations':{'readOnlyHint':v[2],'openWorldHint':not v[2]}} for k,v in TOOLS.items()]})
    if method=='tools/call':
        try:
            out=call(params['name'],params.get('arguments') or {})
            content=out if isinstance(out,list) else [{'type':'text','text':json.dumps(out,ensure_ascii=False)}]
            return result({'content':content,'isError':False})
        except Exception as e: return result({'content':[{'type':'text','text':str(e)}],'isError':True})
    return {'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found'}}

if __name__=='__main__':
    for line in sys.stdin:
        try:
            m=json.loads(line); reply=respond(m)
            if reply is not None: print(json.dumps(reply,ensure_ascii=True),flush=True)
        except Exception as e:
            print(json.dumps({'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':str(e)}}),flush=True)
