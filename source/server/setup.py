"""Select a workspace locally, without replacing other registered projects."""
import json, re
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
import workspace
root=tk.Tk(); root.withdraw()
config=Path.home()/'.free-computer-use'/'config.json'
folder=filedialog.askdirectory(title='free-computer-use: choose project folder',mustexist=True)
if folder:
    try:
        p=workspace.checked(folder)
        name=simpledialog.askstring('Project ID','Enter a unique project ID (letters, numbers, hyphens):',initialvalue=re.sub(r'[^A-Za-z0-9_-]','-',p.name)[:40])
        if name:
            v=workspace.add(config,name,p)
            if messagebox.askyesno('Optional GUI access','Select a trusted test executable? Each GUI operation still asks for consent.'):
                exe=filedialog.askopenfilename(title='Select test application',filetypes=[('Windows executable','*.exe')])
                if exe: v['projects'][name]['ui_executables']=[str(Path(exe).resolve())]; workspace.save(config,v)
            messagebox.showinfo('Saved',f'Project: {name}\n{p}\nRestart plugin session.')
    except (ValueError,OSError,KeyError) as e: messagebox.showerror('Rejected',str(e))
root.destroy()
