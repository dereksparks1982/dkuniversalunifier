"""Firmware workbench window, reached from the existing Firmware Centre."""
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from dfu_readback_gui import open_dfu
from dfu_readback import compare_images
import queue
import threading
from firmware_workbench import (load_image,write_new,encode_ihex,read_bounded,
                                MAX_SOURCE,compile_8051,SimulatedProgrammer)

def open_workbench(parent):
    win=tk.Toplevel(parent)
    win.title("DK Firmware Workbench")
    win.geometry("850x600")
    win.minsize(640,460)
    win.transient(parent)
    tabs=ttk.Notebook(win);tabs.pack(fill="both",expand=True,padx=8,pady=8)
    image_tab=ttk.Frame(tabs,padding=8);tabs.add(image_tab,text="Firmware images")
    source_tab=ttk.Frame(tabs,padding=8);tabs.add(source_tab,text="C source / compile")
    state={"image":None,"raw":None,"name":None,"sim":None,"artifact":None,"busy":False}
    status=tk.StringVar(value="Open an image to inspect or edit. Hardware programming is not connected.")
    ttk.Label(image_tab,textvariable=status,wraplength=760).pack(fill="x",pady=5)
    info=tk.Text(image_tab,height=14,wrap="none",font="TkFixedFont",state="disabled")
    info.pack(fill="both",expand=True)
    def error(e):messagebox.showerror("Firmware Workbench",str(e),parent=win)
    def render():
        image=state["image"]
        info.configure(state="normal");info.delete("1.0","end")
        info.insert("end",f"Base: 0x{image.base:08X} | {len(image.data)} bytes\nSHA-256: {image.sha256}\nFirst 512 bytes:\n\n")
        for offset in range(0,min(512,len(image.data)),16):
            info.insert("end",f"{image.base+offset:08X}  "+image.data[offset:offset+16].hex(" ").upper()+"\n")
        info.configure(state="disabled")
    def open_image():
        path=filedialog.askopenfilename(parent=win,filetypes=[("Firmware images","*.bin *.hex *.ihx"),("All files","*")])
        if not path:return
        try:
            image,raw=load_image(path,int(base.get(),16))
            state.update(image=image,raw=raw,name=Path(path).name,sim=SimulatedProgrammer(image))
            status.set("Image loaded. Original preserved in memory; save a backup before editing.")
            render()
        except Exception as e:error(e)
    def save(kind):
        if state["image"] is None:return
        image=state["image"]
        if kind=="backup":
            ext=Path(state["name"]).suffix or ".bin";data=state["raw"]
        elif kind=="hex":ext=".hex";data=encode_ihex(image)
        else:ext=".bin";data=image.data
        path=filedialog.asksaveasfilename(parent=win,defaultextension=ext)
        if not path:return
        try:
            write_new(path,data)
            status.set("Saved new file: "+Path(path).name+(" (raw BIN does not retain base address)" if kind=="bin" else ""))
        except Exception as e:error(e)
    tools=ttk.Frame(image_tab);tools.pack(fill="x",pady=5)
    ttk.Label(tools,text="BIN base (hex):").pack(side="left")
    base=ttk.Entry(tools,width=10);base.insert(0,"0");base.pack(side="left")
    ttk.Button(tools,text="Open image...",command=open_image).pack(side="left",padx=4)
    for name,kind in (("Save original backup","backup"),("Export BIN","bin"),("Export HEX","hex")):
        ttk.Button(tools,text=name,command=lambda k=kind:save(k)).pack(side="left",padx=2)
    patchrow=ttk.Frame(image_tab);patchrow.pack(fill="x",pady=5)
    ttk.Label(patchrow,text="Address (hex)").pack(side="left")
    address=ttk.Entry(patchrow,width=12);address.pack(side="left",padx=3)
    ttk.Label(patchrow,text="New bytes (hex)").pack(side="left")
    replacement=ttk.Entry(patchrow);replacement.pack(side="left",fill="x",expand=True,padx=3)
    def patch():
        if state["image"] is None:return
        try:
            state["image"]=state["image"].patch(int(address.get(),16),bytes.fromhex(replacement.get()))
            status.set("Edited in memory. Original unchanged.");render()
        except Exception as e:error(e)
    ttk.Button(patchrow,text="Apply edit",command=patch).pack(side="left")
    simrow=ttk.Frame(image_tab);simrow.pack(fill="x",pady=5)
    def simulate(restore=False):
        if state["sim"] is None:return
        try:
            sha=state["sim"].restore() if restore else state["sim"].program(state["image"])
            status.set(("SIMULATED restore verified" if restore else "SIMULATED flash verified")+": "+sha[:16]+"… No hardware changed.")
        except Exception as e:error(e)
    ttk.Button(simrow,text="Simulate flash",command=simulate).pack(side="left")
    ttk.Button(simrow,text="Simulate restore",command=lambda:simulate(True)).pack(side="left",padx=6)
    ttk.Label(simrow,text="Real receiver flashing: not implemented").pack(side="right")
    more=ttk.Frame(image_tab);more.pack(fill="x",pady=4)
    def compare():
        if state["image"] is None:return
        total,ranges=compare_images(state["sim"].backup(),state["image"])
        text="Changed bytes: "+str(total)+"\n"+"\n".join(f"0x{a:08X} - 0x{b:08X}" for a,b in ranges[:32])
        if len(ranges)>32:text+="\nAdditional changed ranges omitted."
        messagebox.showinfo("Compare with original",text,parent=win)
    ttk.Button(more,text="Compare with original",command=compare).pack(side="left")
    ttk.Button(more,text="Physical USB DFU readback...",command=lambda:open_dfu(win)).pack(side="left",padx=5)

    ttk.Label(source_tab,text="Generic 8051 C compiler (SDCC). Not a receiver-specific firmware target.").pack(anchor="w")
    editor=tk.Text(source_tab,wrap="none",font="TkFixedFont",undo=True)
    editor.pack(fill="both",expand=True,pady=6)
    compiler=tk.StringVar()
    row=ttk.Frame(source_tab);row.pack(fill="x")
    ttk.Entry(row,textvariable=compiler).pack(side="left",fill="x",expand=True)
    def choose_compiler():
        path=filedialog.askopenfilename(parent=win,title="Select trusted SDCC executable")
        if path:compiler.set(path)
    ttk.Button(row,text="Select SDCC...",command=choose_compiler).pack(side="left")
    output=tk.Text(source_tab,height=6,wrap="word",state="disabled");output.pack(fill="x",pady=6)
    def show_log(text):
        output.configure(state="normal");output.delete("1.0","end");output.insert("end",text);output.configure(state="disabled")
    def open_source():
        path=filedialog.askopenfilename(parent=win,filetypes=[("C source","*.c"),("All files","*")])
        if path:
            try:
                source=read_bounded(path,MAX_SOURCE).decode("utf-8")
                editor.delete("1.0","end");editor.insert("1.0",source)
            except Exception as e:error(e)
    def save_source():
        path=filedialog.asksaveasfilename(parent=win,defaultextension=".c")
        if path:
            try:write_new(path,editor.get("1.0","end-1c").encode("utf-8"))
            except Exception as e:error(e)
    def export_artifact():
        if state["artifact"] is None:return
        path=filedialog.asksaveasfilename(parent=win,defaultextension=".ihx")
        if path:
            try:write_new(path,state["artifact"])
            except Exception as e:error(e)
    events=queue.Queue()
    def compile_source():
        if state["busy"]:return
        source=editor.get("1.0","end-1c");path=compiler.get()
        if not path:error("Select SDCC first");return
        state.update(busy=True,artifact=None)
        compile_button.configure(state="disabled");export_button.configure(state="disabled")
        show_log("Compiling locally...")
        def worker():
            try:events.put((True,compile_8051(source,path)))
            except Exception as e:events.put((False,str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll():
        try:
            ok,value=events.get_nowait()
        except queue.Empty:pass
        else:
            state["busy"]=False;compile_button.configure(state="normal")
            if ok:
                state["artifact"],log=value
                show_log("Compiled Intel HEX artifact. Not hardware validated.\n"+log)
                export_button.configure(state="normal")
            else:show_log(value)
        win.after(100,poll)
    actions=ttk.Frame(source_tab);actions.pack(fill="x")
    ttk.Button(actions,text="Open C...",command=open_source).pack(side="left")
    ttk.Button(actions,text="Save C as...",command=save_source).pack(side="left",padx=4)
    compile_button=ttk.Button(actions,text="Compile",command=compile_source);compile_button.pack(side="left")
    export_button=ttk.Button(actions,text="Export compiled HEX",command=export_artifact,state="disabled");export_button.pack(side="left",padx=4)
    def close():
        if state["busy"]:messagebox.showinfo("Compile running","Wait for compilation to finish.",parent=win)
        else:win.destroy()
    win.protocol("WM_DELETE_WINDOW",close)
    ttk.Button(win,text="Close",command=close).pack(pady=(0,8))
    poll()
