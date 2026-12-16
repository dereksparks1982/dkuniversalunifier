"""Optional physical DFU readback window; firmware upload only."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import queue
import threading
from pathlib import Path
from dfu_readback import DfuReadback,save_backup,load_backup
from firmware_workbench import digest,write_new

def open_dfu(parent):
    win=tk.Toplevel(parent);win.title("DK Firmware Workbench - USB DFU readback")
    win.geometry("800x490");win.transient(parent)
    ttk.Label(win,text="Physical DFU readback (experimental). Already-in-DFU-mode devices only.\nNot a Logitech Unifying/Bolt programmer. No receiver writes or mode changes.",wraplength=760).pack(anchor="w",padx=12,pady=8)
    tool=tk.StringVar()
    row=ttk.Frame(win,padding=8);row.pack(fill="x")
    ttk.Entry(row,textvariable=tool).pack(side="left",fill="x",expand=True)
    def select_tool():
        p=filedialog.askopenfilename(parent=win,title="Select trusted dfu-util executable")
        if p:tool.set(p)
    ttk.Button(row,text="Choose dfu-util...",command=select_tool).pack(side="left")
    targets=tk.Listbox(win,height=7,exportselection=False)
    targets.pack(fill="both",expand=True,padx=12)
    size=tk.StringVar()
    row=ttk.Frame(win,padding=8);row.pack(fill="x")
    ttk.Label(row,text="Documented upload length (bytes):").pack(side="left")
    ttk.Entry(row,textvariable=size,width=12).pack(side="left")
    status=tk.StringVar(value="Select a local dfu-util, then scan. No auto-download.")
    ttk.Label(win,textvariable=status,wraplength=760).pack(fill="x",padx=12,pady=8)
    state={"targets":[],"backend":None,"backup":None,"busy":False}
    events=queue.Queue()
    def fail(e):messagebox.showerror("DFU readback",str(e),parent=win)
    def work(kind,fn):
        if state["busy"]:return
        state["busy"]=True
        for b in (scan_button,read_button,save_button,inspect_button,export_button):b.configure(state="disabled")
        status.set("Working locally...")
        def run():
            try:events.put((kind,True,fn()))
            except Exception as e:events.put((kind,False,str(e)))
        threading.Thread(target=run,daemon=True).start()
    def scan():
        try:
            backend=DfuReadback(tool.get())
            state.update(targets=[],backend=None)
            targets.delete(0,"end")
            work("scan",lambda:(backend,backend.discover()))
        except Exception as e:fail(e)
    def read():
        selection=targets.curselection()
        if len(selection)!=1:return fail("Select one DFU target")
        target=state["targets"][selection[0]]
        try:n=int(size.get(),10)
        except ValueError:return fail("Enter documented byte count")
        if not messagebox.askyesno("Read firmware",f"Read {n} bytes twice from {target.vid}:{target.pid}, serial {target.serial}?\nOnly use an owned device with a documented standard DFU upload interface.",parent=win):return
        backend=state["backend"]
        work("read",lambda:(target,backend.read(target,n)))
    def save():
        if state["backup"] is None:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".dkfwbackup")
        if p:
            try:save_backup(p,*state["backup"]);status.set("Backup saved without overwriting existing files.")
            except Exception as e:fail(e)
    def inspect():
        p=filedialog.askopenfilename(parent=win,filetypes=[("DK firmware backup","*.dkfwbackup"),("All files","*")])
        if p:
            try:
                target,data=load_backup(p);state["backup"]=(target,data)
                status.set(f"Loaded backup: {target.vid}:{target.pid}, {len(data)} bytes, SHA-256 {digest(data)}")
                save_button.configure(state="normal");export_button.configure(state="normal")
            except Exception as e:fail(e)
    def export():
        if state["backup"] is None:return
        p=filedialog.asksaveasfilename(parent=win,defaultextension=".bin")
        if p:
            try:write_new(p,state["backup"][1]);status.set("BIN exported. Base address is not established by DFU readback.")
            except Exception as e:fail(e)
    def poll():
        try:kind,ok,result=events.get_nowait()
        except queue.Empty:pass
        else:
            state["busy"]=False
            scan_button.configure(state="normal");inspect_button.configure(state="normal")
            if ok and kind=="scan":
                state["backend"],state["targets"]=result
                for t in state["targets"]:
                    targets.insert("end",f"{t.vid}:{t.pid} | {t.name} | {t.serial} | {t.path} | alt {t.alt}")
                status.set(f"{len(state['targets'])} eligible DFU interfaces. Upload support must be confirmed from device documentation.")
            elif ok:
                state["backup"]=result
                status.set(f"Two matching reads: {len(result[1])} bytes. SHA-256 {digest(result[1])}. Save backup now.")
            else:
                status.set("Operation failed; no new backup accepted.")
                fail(result)
            if state["targets"]:read_button.configure(state="normal")
            if state["backup"]:
                save_button.configure(state="normal");export_button.configure(state="normal")
        win.after(100,poll)
    actions=ttk.Frame(win,padding=8);actions.pack(fill="x")
    scan_button=ttk.Button(actions,text="Scan DFU",command=scan);scan_button.pack(side="left")
    read_button=ttk.Button(actions,text="Read firmware twice",command=read,state="disabled");read_button.pack(side="left",padx=4)
    save_button=ttk.Button(actions,text="Save backup",command=save,state="disabled");save_button.pack(side="left")
    inspect_button=ttk.Button(actions,text="Open backup",command=inspect);inspect_button.pack(side="left",padx=4)
    export_button=ttk.Button(actions,text="Export BIN",command=export,state="disabled");export_button.pack(side="left")
    def close():
        if state["busy"]:return fail("Finish the current read operation before closing")
        win.destroy()
    ttk.Button(actions,text="Close",command=close).pack(side="right")
    win.protocol("WM_DELETE_WINDOW",close)
    poll()
