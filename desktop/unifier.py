#!/usr/bin/env python3
"""DK Universal Unifier: traditional standalone receiver wizard."""
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox

ROOT = Path(__file__).resolve().parent.parent
EXE = "dkunifier.exe" if os.name == "nt" else "dkunifier"
def engine_path():
    for p in (Path(__file__).resolve().parent / EXE, ROOT / "target" / "release" / EXE, ROOT / "target" / "debug" / EXE):
        if p.is_file():
            return str(p)
    raise FileNotFoundError("Receiver engine not found. Build dkunifier before launching.")

class Wizard:
    def __init__(self, root):
        self.root = root
        root.title("DK Universal Unifier")
        root.geometry("620x420")
        root.minsize(600, 400)
        root.configure(bg="#ededed")
        self.events = queue.Queue()
        self.busy = False
        self.proc = None
        self.cancel_requested = False
        self.closing = False
        self.receivers = []
        self.selected = None
        self.slot = None
        self.page = "welcome"
        style = ttk.Style(root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TButton", padding=(10, 5))
        top = tk.Frame(root, bg="#ffffff", height=70)
        top.pack(fill="x")
        tk.Label(top, text="DK Universal Unifier", font=("TkDefaultFont", 17, "bold"), bg="white", fg="#222222").pack(anchor="w", padx=20, pady=(12, 0))
        tk.Label(top, text="Wireless receiver setup  |  DK Softworks", bg="white", fg="#555555").pack(anchor="w", padx=22, pady=(0, 10))
        tk.Frame(root, bg="#e67e22", height=4).pack(fill="x")
        self.body = ttk.Frame(root, padding=20)
        self.body.pack(fill="both", expand=True)
        ttk.Separator(root).pack(fill="x")
        footer = ttk.Frame(root, padding=(12, 10))
        footer.pack(fill="x")
        self.advanced_btn = ttk.Button(footer, text="Advanced...", command=self.advanced)
        self.advanced_btn.pack(side="left")
        self.cancel_btn = ttk.Button(footer, text="Cancel", command=self.close)
        self.cancel_btn.pack(side="right", padx=3)
        self.next_btn = ttk.Button(footer, text="Next >", command=self.next)
        self.next_btn.pack(side="right", padx=3)
        self.back_btn = ttk.Button(footer, text="< Back", command=self.welcome)
        self.back_btn.pack(side="right", padx=3)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(80, self.poll)
        self.welcome()

    def clear(self, title, text):
        for widget in self.body.winfo_children():
            widget.destroy()
        ttk.Label(self.body, text=title, font=("TkDefaultFont", 15, "bold")).pack(anchor="w", pady=(0, 12))
        ttk.Label(self.body, text=text, wraplength=540, justify="left").pack(anchor="w", pady=(0, 14))

    def controls(self, next_text="Next >", enabled=True, back=True, advanced=True, cancel="Cancel"):
        self.next_btn.configure(text=next_text, state="normal" if enabled else "disabled")
        self.back_btn.configure(state="normal" if back else "disabled")
        self.advanced_btn.configure(state="normal" if advanced else "disabled")
        self.cancel_btn.configure(text=cancel)

    def welcome(self):
        if self.busy: return
        self.page = "welcome"
        self.clear("Welcome", "Connect your wireless USB receiver to your computer. This wizard will help you connect a compatible mouse or keyboard.")
        ttk.Label(self.body, text="Click Next to find your receiver.").pack(anchor="w", pady=10)
        self.controls(back=False)

    def next(self):
        if self.busy: return
        if self.page == "welcome" or self.page == "retry":
            self.scan()
        elif self.page == "select":
            self.start_pair()
        elif self.page == "test":
            if self.works.get() != "yes":
                messagebox.showinfo("Test your device", "The receiver reported a pairing, but you have not confirmed the device works. Try it again or close the wizard. Existing pairings are not removed.")
                return
            self.page = "finish"
            self.clear("Setup complete", "Your device is paired and you confirmed that it works. Click Finish to close DK Universal Unifier.")
            self.controls("Finish", back=False, advanced=False)
        elif self.page == "finish":
            self.root.destroy()

    def run_read(self, command, event, timeout):
        self.busy = True
        def work():
            try:
                p = subprocess.run([engine_path(), command], capture_output=True, text=True, timeout=timeout)
                if p.returncode: raise RuntimeError(p.stderr.strip() or "Receiver engine failed.")
                data = json.loads(p.stdout)
                if not isinstance(data, list): raise ValueError("Invalid receiver response")
                self.events.put((event, data))
            except Exception as e:
                self.events.put(("read_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def scan(self):
        self.page = "scan"
        self.clear("Finding your receiver", "Please leave your USB receiver connected.")
        self.controls(enabled=False, back=False, advanced=False)
        self.run_read("list", "receivers", 25)

    def choose(self, data):
        self.receivers = [r for r in data if r.get("protocol") == "logitech_unifying" and isinstance(r.get("uid"), str) and r["uid"].strip()]
        self.page = "select"
        if not self.receivers:
            self.page = "retry"
            self.clear("No usable Unifying receiver found", "Check that a Logitech Unifying receiver is connected and that this computer allows access to it. Bolt and other protocols are not enabled for pairing in this build.")
            self.controls("Retry")
            return
        self.clear("Select your receiver", "Select the receiver you wish to use. Only the selected receiver will be opened for pairing.")
        self.choice = tk.Listbox(self.body, height=5, exportselection=False)
        self.choice.pack(fill="x")
        for r in self.receivers:
            self.choice.insert("end", "Logitech Unifying  |  %04X  |  %s" % (r["product_id"], r["uid"]))
        self.choice.selection_set(0)
        self.controls()

    def start_pair(self):
        selection = self.choice.curselection()
        if not selection: return
        self.selected = self.receivers[selection[0]]
        self.page = "pair"
        self.clear("Connect your device", "Leave the new mouse or keyboard switched off. The wizard will tell you when to switch it on.")
        self.status = tk.StringVar(value="Opening the receiver...")
        ttk.Label(self.body, textvariable=self.status, wraplength=530).pack(anchor="w", pady=12)
        self.controls(enabled=False, back=False, advanced=False)
        self.busy = True
        self.cancel_requested = False
        r = self.selected
        def work():
            paired = None
            error = None
            try:
                # stdin remains open until cancellation, including when the GUI closes.
                p = subprocess.Popen([engine_path(), "pair", str(r["product_id"]), r["uid"], "--confirm"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
                self.events.put(("process", p))
                # Drain stderr concurrently so a noisy driver cannot block stdout.
                errs = []
                def drain():
                    for line in p.stderr: errs.append(line)
                reader = threading.Thread(target=drain, daemon=True)
                reader.start()
                for line in p.stdout:
                    msg = json.loads(line)
                    if msg.get("event") == "searching": self.events.put(("searching", None))
                    elif msg.get("event") == "paired": paired = msg.get("slot")
                    elif msg.get("event") == "error": error = msg.get("message")
                code = p.wait()
                reader.join(timeout=1)
                if code or not isinstance(paired, int):
                    raise RuntimeError(error or "".join(errs).strip() or "Pairing was not confirmed.")
                self.events.put(("paired", paired))
            except Exception as e:
                self.events.put(("pair_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def cancel_pair(self):
        self.cancel_requested = True
        if self.proc is not None and self.proc.stdin is not None:
            try: self.proc.stdin.close()
            except OSError: pass
        if self.page == "pair":
            self.status.set("Cancelling safely. Please keep the receiver connected.")
        self.cancel_btn.configure(state="disabled")

    def close(self):
        if self.busy:
            self.closing = True
            if self.page == "pair": self.cancel_pair()
            else: self.cancel_btn.configure(state="disabled")
        else:
            self.root.destroy()

    def test_device(self, slot):
        self.slot = slot
        self.page = "test"
        self.clear("Test your device", "The receiver confirmed pairing in slot %d. Move your new mouse or type in the box using your new keyboard. Does it work?" % slot)
        ttk.Entry(self.body).pack(fill="x", pady=(0, 8))
        self.works = tk.StringVar(value="")
        ttk.Radiobutton(self.body, text="Yes, the device is working", variable=self.works, value="yes").pack(anchor="w")
        ttk.Radiobutton(self.body, text="No, not yet", variable=self.works, value="no").pack(anchor="w")
        self.controls(back=False, advanced=False)

    def advanced(self):
        if self.busy: return
        self.page = "advanced"
        self.clear("Advanced receiver management", "Reading connected receivers and their paired devices...")
        self.controls(enabled=False, back=False, advanced=False)
        self.run_read("inventory", "inventory", 50)

    def show_inventory(self, data):
        self.clear("Advanced receiver management", "Select a receiver or device to inspect its reported details.")
        pane = ttk.Panedwindow(self.body, orient="horizontal")
        pane.pack(fill="both", expand=True)
        tree = ttk.Treeview(pane, show="tree", selectmode="browse", height=6)
        detail = tk.Text(pane, width=28, height=7, wrap="word", relief="sunken")
        pane.add(tree, weight=1)
        pane.add(detail, weight=1)
        values = {}
        for item in data:
            r = item.get("receiver", {})
            node = tree.insert("", "end", text=r.get("name") or "Receiver", open=True)
            values[node] = "Product ID: %04X\nReceiver ID: %s" % (r.get("product_id", 0), r.get("unique_id") or "Unavailable")
            for d in item.get("paired", []):
                name = d.get("codename") or "Device in slot %s" % d.get("slot", "?")
                child = tree.insert(node, "end", text=name)
                b = (d.get("battery") or {}).get("percentage")
                values[child] = "%s\nSlot: %s\nStatus: %s\nBattery: %s" % (name, d.get("slot"), "Online" if d.get("online") else "Offline", str(b) + "%" if b is not None else "Unavailable")
        def select(_=None):
            detail.configure(state="normal")
            detail.delete("1.0", "end")
            key = tree.selection()
            detail.insert("end", values.get(key[0], "") if key else "")
            detail.configure(state="disabled")
        tree.bind("<<TreeviewSelect>>", select)
        if tree.get_children(): tree.selection_set(tree.get_children()[0])
        select()
        ttk.Button(self.body, text="Refresh", command=self.advanced).pack(anchor="w", pady=5)
        self.controls(enabled=False, back=True, advanced=False)

    def poll(self):
        try:
            while True:
                event, data = self.events.get_nowait()
                if event == "process":
                    self.proc = data
                    if self.cancel_requested or self.closing: self.cancel_pair()
                elif event == "searching":
                    if not self.cancel_requested:
                        self.status.set("Switch the new device OFF and then ON now.")
                else:
                    self.busy = False
                    self.proc = None
                    self.cancel_btn.configure(state="normal")
                    if self.closing:
                        self.root.destroy()
                        return
                    if event == "receivers": self.choose(data)
                    elif event == "inventory": self.show_inventory(data)
                    elif event == "paired": self.test_device(data)
                    else:
                        self.page = "retry"
                        self.clear("Unable to complete setup", str(data))
                        self.controls("Retry")
        except queue.Empty:
            pass
        self.root.after(80, self.poll)

if __name__ == "__main__":
    root = tk.Tk()
    Wizard(root)
    root.mainloop()
