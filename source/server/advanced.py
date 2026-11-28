"""Bounded project diagnostics and explicitly approved local UI operations."""
import ast, base64, collections, hashlib, io, json, os, re, shutil, subprocess, time
from pathlib import Path
import bridge as b

S=b.s; N=b.n; O=b.obj
TOOLS={}
def tool(name, description, properties, required=(), read=True):
    def wrap(fn):
        TOOLS[name]=(description,O(properties,required),read,fn); return fn
    return wrap

def bounded_json(value, maximum=24000):
    if len(json.dumps(value,ensure_ascii=False))>maximum: raise ValueError('Result exceeds budget; select a smaller range')
    return value

@tool('project_summary','Summarize project structure and languages',{'folder':S()})
def summary(root,c,a):
    entries,more=b.files(root,b.path(a.get('folder','.'),root),500)
    return {'files_scanned':len(entries),'bytes_scanned':sum(x['size'] for x in entries),'extensions':dict(collections.Counter(Path(x['path']).suffix or '(none)' for x in entries)),'sample':entries[:20],'truncated':more}

@tool('file_metadata','Inspect file size and timestamp',{'path':S()},['path'])
def metadata(root,c,a):
    p=b.path(a['path'],root); st=p.stat()
    return {'path':a['path'],'bytes':st.st_size,'mtime_ns':st.st_mtime_ns,'is_file':p.is_file()}

@tool('read_many','Read several relevant source files within one shared output budget',{'paths':S(),'count':N(1,150,60)},['paths'])
def read_many(root,c,a):
    paths=json.loads(a['paths']); count=a.get('count',60)
    if not isinstance(paths,list) or not 1<=len(paths)<=12 or not all(isinstance(x,str) for x in paths): raise ValueError('paths must be JSON array of 1–12 strings')
    results=[]; omitted=[]
    for name in paths:
        r={'path':name,**b.read_lines(b.path(name,root),1,count)}
        if len(json.dumps(results+[r],ensure_ascii=False))>22000: omitted.append(name); continue
        results.append(r)
    return {'results':results,'omitted':omitted}

@tool('validate_json','Validate JSON syntax without executing code',{'path':S()},['path'])
def validate_json(root,c,a):
    p=b.path(a['path'],root)
    if p.stat().st_size>1_000_000: raise ValueError('Input too large')
    try: value=json.loads(p.read_text(encoding='utf-8')); return {'valid':True,'type':type(value).__name__}
    except (ValueError,UnicodeError) as e: return {'valid':False,'error':str(e)}

@tool('python_symbols','Inspect Python definitions without executing source',{'path':S()},['path'])
def symbols(root,c,a):
    p=b.path(a['path'],root)
    if p.suffix!='.py' or p.stat().st_size>1_000_000: raise ValueError('Expected Python source <= 1 MB')
    try: tree=ast.parse(p.read_text(encoding='utf-8'))
    except SyntaxError as e: return {'valid':False,'line':e.lineno,'error':e.msg}
    out=[{'name':n.name,'kind':type(n).__name__,'line':n.lineno} for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]
    return {'valid':True,'symbols':out[:150],'truncated':len(out)>150}

@tool('preview_diff','Preview a proposed text replacement without writing',{'path':S(),'content':S()},['path','content'])
def preview_diff(root,c,a):
    import difflib
    p=b.path(a['path'],root,False)
    if not b.is_text(p) or len(a['content'].encode())>b.MAX_TEXT or (p.exists() and p.stat().st_size>b.MAX_TEXT): raise ValueError('Text budget exceeded')
    old=p.read_bytes() if p.exists() else b''
    diff=''.join(difflib.unified_diff(old.decode('utf-8',errors='replace').splitlines(True),a['content'].splitlines(True),fromfile='old',tofile='new'))
    return {'diff':diff[:22000],'truncated':len(diff)>22000,'expected_sha256':hashlib.sha256(old).hexdigest() if p.exists() else 'NEW'}

@tool('make_folder','Create a project subdirectory with local approval',{'path':S()},['path'],False)
def mkdir(root,c,a):
    p=b.path(a['path'],root,False)
    if p.exists() or not p.parent.is_dir(): raise ValueError('Choose a new directory with existing parent')
    b.approve('Create folder',str(p)); p=b.path(a['path'],root,False); p.mkdir()
    return {'created':a['path']}

def git(root, argv, timeout=20):
    exe=shutil.which('git')
    if not exe: raise RuntimeError('Install Git locally and add it to PATH')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
    env.update(GIT_TERMINAL_PROMPT='0',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_SYSTEM=os.devnull,GIT_OPTIONAL_LOCKS='0')
    import tempfile
    with tempfile.TemporaryFile() as f:
        proc=subprocess.Popen([exe,'-c','core.hooksPath='+os.devnull,'-c','credential.helper=','-c','core.fsmonitor=false','-c','protocol.file.allow=never','-c','protocol.ext.allow=never',*argv],cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,shell=False)
        try: code=proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired: proc.kill(); proc.wait(); code=None
        size=f.tell(); f.seek(max(0,size-20000)); out=f.read(20000).decode('utf-8','replace')
    return {'exit_code':code,'output':out,'truncated':size>20000,'timed_out':code is None}

def repo(root, a):
    p=b.path(a.get('folder','.'),root)
    if not (p/'.git').is_dir() or (p/'.git').is_symlink(): raise ValueError('Select a repository root inside the project')
    return p

@tool('git_status','Read Git status of selected repository',{'folder':S()})
def git_status(root,c,a): return git(repo(root,a),['status','--short','--untracked-files=normal'])
@tool('git_log','Read recent Git commit metadata',{'folder':S(),'count':N(1,30,10)})
def git_log(root,c,a): return git(repo(root,a),['log','--no-show-signature','--format=%h %s','-n',str(a.get('count',10))])
@tool('git_diffstat','Read changed-file statistics',{'folder':S()})
def git_diffstat(root,c,a): return git(repo(root,a),['diff','--no-ext-diff','--no-textconv','--stat'])

@tool('clone_github','Clone a public HTTPS GitHub repository into a new project folder with local approval',{'url':S(),'destination':S()},['url','destination'],False)
def clone(root,c,a):
    url=a['url']; p=b.path(a['destination'],root,False)
    if not re.fullmatch(r'https://github\.com/[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}(?:\.git)?',url) or url.rsplit('/',1)[-1] in ('.','..'): raise ValueError('Only public github.com owner/repository HTTPS URLs')
    if p.exists() or not p.parent.is_dir(): raise ValueError('Choose a new destination with existing parent')
    b.approve('Clone repository',f'URL: {url}\nDestination: {p}\nDownload source only; do not execute it.')
    p=b.path(a['destination'],root,False)
    if p.exists(): raise ValueError('Destination already exists')
    return git(root,['-c','http.followRedirects=false','clone','--depth','1','--no-recurse-submodules','--',url,str(p)],timeout=90)

# UI is scoped to a foreground window belonging to an executable explicitly selected locally.
# No screen recording, background capture, or unrestricted desktop control.
def ui_context(c):
    if os.name!='nt': raise RuntimeError('Windows interactive session required')
    import ctypes
    from ctypes import wintypes as w
    u=ctypes.WinDLL('user32',use_last_error=True); k=ctypes.WinDLL('kernel32',use_last_error=True)
    u.GetForegroundWindow.restype=w.HWND; u.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
    u.GetWindowRect.argtypes=[w.HWND,ctypes.POINTER(w.RECT)]; u.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,ctypes.c_int]
    u.WindowFromPoint.argtypes=[w.POINT]; u.WindowFromPoint.restype=w.HWND
    u.GetAncestor.argtypes=[w.HWND,w.UINT]; u.GetAncestor.restype=w.HWND
    k.OpenProcess.argtypes=[w.DWORD,w.BOOL,w.DWORD]; k.OpenProcess.restype=w.HANDLE
    k.QueryFullProcessImageNameW.argtypes=[w.HANDLE,w.DWORD,w.LPWSTR,ctypes.POINTER(w.DWORD)]; k.CloseHandle.argtypes=[w.HANDLE]
    try: u.SetProcessDPIAware()
    except Exception: pass
    hwnd=u.GetForegroundWindow(); pid=w.DWORD(); u.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
    proc=k.OpenProcess(0x1000,False,pid.value)
    if not proc: raise PermissionError('Cannot identify foreground process')
    try:
        buf=ctypes.create_unicode_buffer(32768); size=w.DWORD(len(buf))
        if not k.QueryFullProcessImageNameW(proc,0,buf,ctypes.byref(size)): raise PermissionError('Cannot identify foreground executable')
        executable=Path(buf.value).resolve()
    finally: k.CloseHandle(proc)
    allowed=[Path(x).resolve() for x in c.get('ui_executables',[]) if isinstance(x,str)]
    if executable not in allowed: raise PermissionError('Foreground executable not selected in local setup')
    r=w.RECT(); title=ctypes.create_unicode_buffer(512); u.GetWindowTextW(hwnd,title,len(title))
    if not u.GetWindowRect(hwnd,ctypes.byref(r)) or r.right<=r.left or r.bottom<=r.top: raise RuntimeError('Invalid window rectangle')
    return u,hwnd,pid.value,(r.left,r.top,r.right,r.bottom),title.value

def consent_ui(c,label,detail):
    before=ui_context(c); b.approve(label,f'Window: {before[4]}\n{detail}\nOnly this selected foreground window. Close sensitive content first.')
    time.sleep(.25); after=ui_context(c)
    if before[1:4]!=after[1:4]: raise PermissionError('Window or geometry changed; retry with target focused')
    return after

@tool('window_info','Inspect selected foreground window geometry and title with consent',{},(),False)
def window_info(root,c,a):
    _,hwnd,pid,rect,title=consent_ui(c,'Inspect window','Read window title and coordinates?')
    return {'title':title,'pid':pid,'rectangle':rect,'window_handle':hwnd}

@tool('observe_window','Return semantic UI Automation controls of the selected foreground test window; not a live stream',{'limit':N(1,150,60)},(),False)
def observe(root,c,a):
    _,hwnd,pid,rect,title=consent_ui(c,'Inspect interface','Read accessible control names and types?')
    from pywinauto import Desktop
    win=Desktop(backend='uia').window(handle=hwnd)
    out=[]; limit=a.get('limit',60)
    for item in win.descendants()[:limit]:
        e=item.element_info
        if e.process_id!=pid or getattr(e,'control_type','')=='Document': continue
        if e.control_type=='Edit' and e.element.CurrentIsPassword: continue
        r=e.rectangle
        out.append({'name':str(e.name)[:180],'type':e.control_type,'automation_id':str(e.automation_id)[:120],'rect':[r.left,r.top,r.right,r.bottom]})
    if ui_context(c)[1:4]!=(hwnd,pid,rect): raise PermissionError('Window changed during inspection')
    return bounded_json({'title':title,'controls':out,'limit':limit})

@tool('capture_window','Capture 1–6 frames of the selected foreground window into memory, with local consent and a shared payload limit',{'count':N(1,6,1),'interval_ms':N(200,1500,500)},(),False)
def capture(root,c,a):
    from PIL import ImageGrab
    before=consent_ui(c,'Capture window',f"Send up to {a.get('count',1)} screenshot(s) to this chat?")
    out=[]; used=0; count=a.get('count',1)
    for i in range(count):
        if ui_context(c)[1:4]!=before[1:4]: raise PermissionError('Window changed; capture stopped')
        im=ImageGrab.grab(bbox=before[3],all_screens=True); im.thumbnail((1280,720))
        with io.BytesIO() as buf:
            im.convert('RGB').save(buf,'JPEG',quality=65); data=base64.b64encode(buf.getvalue()).decode('ascii')
        im.close()
        if ui_context(c)[1:4]!=before[1:4]: raise PermissionError('Window changed during capture')
        if used+len(data)>1_800_000: break
        used+=len(data); out.append({'type':'image','data':data,'mimeType':'image/jpeg'})
        if i+1<count: time.sleep(a.get('interval_ms',500)/1000)
    if not out: raise ValueError('Capture exceeds payload budget')
    return [{'type':'text','text':json.dumps({'captured':len(out),'requested':count,'stored_on_disk':False,'window_rectangle':before[3],'max_image_dimensions':[1280,720]})},*out]

@tool('click_window','Click a point relative to a selected foreground test window with local approval',{'x':N(0,16384,0),'y':N(0,16384,0)},['x','y'],False)
def click(root,c,a):
    import ctypes
    from ctypes import wintypes as w
    u,hwnd,pid,r,_=consent_ui(c,'Click window',f"Click relative coordinates {a['x']}, {a['y']}?")
    x=r[0]+a['x']; y=r[1]+a['y']
    if not (r[0]<=x<r[2] and r[1]<=y<r[3]): raise ValueError('Point outside window')
    if u.GetAncestor(u.WindowFromPoint(w.POINT(x,y)),2)!=hwnd: raise PermissionError('Point obscured by a different window')
    if not u.SetCursorPos(x,y): raise RuntimeError('Could not move cursor')
    if ui_context(c)[1:4]!=(hwnd,pid,r) or u.GetAncestor(u.WindowFromPoint(w.POINT(x,y)),2)!=hwnd: raise PermissionError('Window changed')
    u.mouse_event(2,0,0,0,0); u.mouse_event(4,0,0,0,0)
    return {'clicked':True,'relative':[a['x'],a['y']]}

@tool('press_window_key','Press a single navigation key in selected foreground test window after local approval',{'key':S()},['key'],False)
def key(root,c,a):
    keys={'TAB':9,'LEFT':37,'UP':38,'RIGHT':39,'DOWN':40,'HOME':36,'END':35,'ESC':27,'ENTER':13,'SPACE':32}
    v=keys.get(a['key'].upper())
    if v is None: raise ValueError('Only navigation keys; no shortcuts')
    u,hwnd,pid,r,_=consent_ui(c,'Press key',f"Press {a['key']}?")
    if ui_context(c)[1:4]!=(hwnd,pid,r): raise PermissionError('Window changed')
    u.keybd_event(v,0,0,0); u.keybd_event(v,0,2,0)
    return {'pressed':a['key']}

@tool('set_edit_text','Set text in one uniquely identified non-password UI Automation Edit control with local approval',{'automation_id':S(),'text':S()},['automation_id','text'],False)
def set_edit_text(root,c,a):
    target=a['automation_id']; value=a['text']
    if not target or len(target)>120 or len(value)>1000 or any(ord(ch)<32 for ch in value): raise ValueError('Use a control ID and up to 1000 printable characters')
    _,hwnd,pid,r,_=consent_ui(c,'Set edit text',f'Control: {target}\nText: {value}\nReplace the contents of this edit control?')
    from pywinauto import Desktop
    edits=Desktop(backend='uia').window(handle=hwnd).descendants(control_type='Edit')
    matches=[e for e in edits if e.element_info.automation_id==target and e.element_info.process_id==pid]
    if len(matches)!=1: raise ValueError('Control ID must uniquely identify an edit control')
    e=matches[0]
    if e.element_info.element.CurrentIsPassword or not e.is_visible() or not e.is_enabled(): raise PermissionError('Password, hidden or disabled control not permitted')
    if ui_context(c)[1:4]!=(hwnd,pid,r): raise PermissionError('Window changed')
    e.set_edit_text(value)
    return {'updated':True,'automation_id':target}
