#!/usr/bin/env python3
"""Foreground Compile window. No user-system installation."""
import argparse
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox

# Native launcher starts Python in isolated mode.
sys.path.insert(0,str(Path(__file__).resolve().parent))
from builder_core import build,metadata

ROOT=Path(__file__).resolve().parent.parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build",action="store_true",help="Producer smoke-test mode")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if args.build:
        if args.output is None: parser.error("--build requires --output")
        build(ROOT,args.output)
        return
    window=tk.Tk()
    window.title("DK Universal Builder")
    window.geometry("650x460")
    window.minsize(560,390)
    try:
        info=metadata(ROOT)
    except Exception as e:
        messagebox.showerror("DK Universal Builder",str(e),parent=window)
        window.destroy()
        return
    ttk.Label(window,text="DK Universal Builder",font=("TkDefaultFont",18,"bold")).pack(anchor="w",padx=18,pady=(16,4))
    ttk.Label(window,text="DK Universal Unifier "+info["version"]+" | Linux x86-64\nCompile a portable application. No installation or downloads.").pack(anchor="w",padx=18)
    destination=tk.StringVar(value=str(ROOT.parent/("DK Universal Unifier "+info["version"]+" Linux")))
    row=ttk.Frame(window,padding=12)
    row.pack(fill="x")
    ttk.Entry(row,textvariable=destination).pack(side="left",fill="x",expand=True)
    def browse():
        folder=filedialog.askdirectory(parent=window)
        if folder:
            destination.set(str(Path(folder)/("DK Universal Unifier "+info["version"]+" Linux")))
    ttk.Button(row,text="Choose folder...",command=browse).pack(side="right",padx=(6,0))
    logview=tk.Text(window,height=12,wrap="word",state="disabled")
    logview.pack(fill="both",expand=True,padx=12,pady=(0,6))
    footer=ttk.Frame(window,padding=12)
    footer.pack(fill="x")
    events=queue.Queue()
    busy=False
    result=None
    def append(line):
        logview.configure(state="normal")
        logview.insert("end",line+"\n")
        logview.see("end")
        logview.configure(state="disabled")
    def start():
        nonlocal busy,result
        if busy:return
        if not destination.get().strip():return
        output=Path(destination.get()).expanduser()
        busy=True;result=None
        compile_button.configure(state="disabled")
        open_button.configure(state="disabled")
        def work():
            try:
                exe=build(ROOT,output,lambda line:events.put(("log",line)))
                events.put(("done",exe))
            except Exception as e:
                events.put(("error",str(e)))
        threading.Thread(target=work,daemon=True).start()
    def poll():
        nonlocal busy,result
        try:
            while True:
                kind,value=events.get_nowait()
                if kind=="log":append(value)
                else:
                    busy=False
                    compile_button.configure(state="normal")
                    if kind=="done":
                        result=value
                        open_button.configure(state="normal")
                        append("Finished. Open the application or double-click it in the output folder.")
                    else:
                        append("Build failed: "+value)
                        messagebox.showerror("Compilation failed",value,parent=window)
        except queue.Empty:pass
        window.after(80,poll)
    def launch():
        if result is not None:
            try:subprocess.Popen([str(result)],cwd=result.parent)
            except OSError as e:messagebox.showerror("Launch failed",str(e),parent=window)
    def close():
        if busy:
            messagebox.showinfo("Compilation in progress","Finish the current compile before closing.",parent=window)
        else:window.destroy()
    compile_button=ttk.Button(footer,text="Compile",command=start)
    compile_button.pack(side="left")
    open_button=ttk.Button(footer,text="Open application",command=launch,state="disabled")
    open_button.pack(side="left",padx=8)
    ttk.Button(footer,text="Close",command=close).pack(side="right")
    window.protocol("WM_DELETE_WINDOW",close)
    poll()
    window.mainloop()

if __name__=="__main__":main()
