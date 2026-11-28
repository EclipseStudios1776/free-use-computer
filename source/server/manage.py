"""Local CLI; register projects, test protocol, or run stdio MCP."""
import argparse, json, sys
from pathlib import Path
import workspace
CONFIG=Path.home()/'.free-computer-use'/'config.json'
def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('add'); a.add_argument('id'); a.add_argument('folder',nargs='?',default='.')
    a=sub.add_parser('select'); a.add_argument('id')
    a=sub.add_parser('task'); a.add_argument('id'); a.add_argument('name'); a.add_argument('argv',nargs=argparse.REMAINDER)
    a=sub.add_parser('sandbox'); a.add_argument('id'); a.add_argument('image')
    a=sub.add_parser('ui'); a.add_argument('id'); a.add_argument('exe')
    sub.add_parser('list'); sub.add_parser('serve'); sub.add_parser('doctor')
    a=p.parse_args()
    if a.cmd=='serve':
        import runpy; runpy.run_path(str(Path(__file__).with_name('bridge.py')),run_name='__main__'); return
    if a.cmd=='add': workspace.add(CONFIG,a.id,a.folder); print('Registered:',a.id); return
    if a.cmd=='doctor':
        import bridge, shutil, importlib.util
        print(json.dumps({'python':sys.version,'git':bool(shutil.which('git')),'docker':bool(shutil.which('docker')),'Pillow':bool(importlib.util.find_spec('PIL')),'pywinauto':bool(importlib.util.find_spec('pywinauto')),'tools':len(bridge.TOOLS),'status':bridge.status()},indent=2)); return
    v=json.loads(CONFIG.read_text(encoding='utf8'))
    if a.cmd=='select':
        r,_=workspace.resolve(v,a.id); v.update(active_project=a.id,workspace=str(r)); workspace.save(CONFIG,v); print('Selected:',a.id)
    elif a.cmd in {'task','sandbox','ui'}:
        import re
        workspace.resolve(v,a.id); v['projects']=workspace.roots(v); entry=v['projects'][a.id]
        if a.cmd=='task':
            argv=a.argv[1:] if a.argv and a.argv[0]=='--' else a.argv
            if not argv or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}',a.name): raise ValueError('Provide a task ID and executable arguments')
            entry.setdefault('tasks',{})[a.name]=argv
        elif a.cmd=='sandbox':
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._/:@-]{0,180}',a.image): raise ValueError('Invalid local Docker image name')
            entry['sandbox_image']=a.image
        else:
            exe=Path(a.exe).resolve(strict=True)
            if not exe.is_file() or exe.suffix.casefold()!='.exe': raise ValueError('Select one trusted Windows executable')
            entry['ui_executables']=[str(exe)]
        workspace.save(CONFIG,v); print('Saved:',a.cmd,a.id)
    else: print(json.dumps(workspace.roots(v),indent=2))
if __name__=='__main__': main()
