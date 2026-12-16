#!/usr/bin/env python3
"""DK Universal Unifier: traditional standalone receiver wizard."""
import json
import os
import sys
import shutil
import platform
from health_report import build_health_report
from firmware_model import report as firmware_report
from firmware_workbench_gui import open_workbench
from fwupd_adapter import read_export, render as render_fwupd
from bolt_model import passkey_instructions, selection_command
from presence_monitor import PresenceState, presence_signature
from pathlib import Path
import queue
import subprocess
import threading
import time
from receiver_model import receiver_choices, pairing_message, device_label, battery_label, receiver_details, device_details, merge_inventory, removal_arguments
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

ROOT = Path(__file__).resolve().parent.parent
FROZEN = getattr(sys, "frozen", False)
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else ROOT
EXE = "dkunifier.exe" if os.name == "nt" else "dkunifier"
def engine_path():
    candidates = (APP_DIR / EXE,) if FROZEN else (Path(__file__).resolve().parent / EXE, ROOT / "target" / "release" / EXE, ROOT / "target" / "debug" / EXE)
    for p in candidates:
        if p.is_file():
            return str(p)
    raise FileNotFoundError("Receiver engine not found. Keep the application and its bundled engine together." if FROZEN else "Receiver engine not found. Build dkunifier before launching.")

def engine_options():
    # Windows GUI must not flash a console every time it reads a receiver.
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}

def engine_version():
    p = subprocess.run([engine_path(), "--version"], capture_output=True, text=True, timeout=15, **engine_options())
    if p.returncode or not p.stdout.strip().startswith("DK Universal Unifier "):
        raise RuntimeError(p.stderr.strip() or "Receiver engine version unavailable")
    return p.stdout.strip()

def permission_helper():
    if sys.platform != "linux":
        return None
    p = APP_DIR / "packaging" / "linux" / "enable-receiver-access.sh"
    return p if p.is_file() else None

class Wizard:
    def __init__(self, root):
        self.root = root
        root.title("DK Universal Unifier")
        root.geometry("680x510")
        root.minsize(620, 460)
        root.configure(bg="#ededed")
        self.events = queue.Queue()
        self.busy = False
        self.proc = None
        self.cancel_requested = False
        self.closing = False
        self.allow_bolt = tk.BooleanVar(value=False)
        self.receivers = []
        self.selected = None
        self.slot = None
        self.deadline = None
        self.page = "welcome"
        self.monitor_enabled = False
        self.monitor_pending = False
        self.monitor_generation = 0
        self.monitor_after = None
        self.presence = PresenceState()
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
        ttk.Button(footer, text="About", command=self.about).pack(side="left", padx=4)
        self.cancel_btn = ttk.Button(footer, text="Cancel", command=self.close)
        self.cancel_btn.pack(side="right", padx=3)
        self.next_btn = ttk.Button(footer, text="Next >", command=self.next)
        self.next_btn.pack(side="right", padx=3)
        self.back_btn = ttk.Button(footer, text="< Back", command=self.back)
        self.back_btn.pack(side="right", padx=3)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(80, self.poll)
        self.welcome()

    def about(self):
        if self.busy: return
        try:
            version = engine_version()
        except Exception as e:
            version = str(e)
        messagebox.showinfo("About DK Universal Unifier", version + "\nDK Softworks\nStandalone wireless receiver setup\nIndependent of Logitech and Media Window.")

    def enable_access(self):
        if self.busy: return
        helper = permission_helper()
        if helper is None:
            messagebox.showerror("Receiver access", "Linux permission setup is not included in this copy.")
            return
        if not messagebox.askyesno("Enable receiver access", "Open a terminal to install a narrowly scoped receiver access rule? Ubuntu will ask for your administrator password. The wizard itself will remain unprivileged.", default="no"):
            return
        # Execute the ordinary-user helper in a terminal, so sudo can authenticate.
        for name, prefix in (("gnome-terminal", ["--wait", "--"]), ("konsole", ["--nofork", "-e"]), ("xterm", ["-e"])):
            terminal = shutil.which(name)
            if not terminal: continue
            try:
                subprocess.Popen([terminal, *prefix, "sh", str(helper)])
                messagebox.showinfo("Receiver access", "Complete the permission setup in the terminal, reconnect your receiver, then click Retry.")
                return
            except OSError:
                continue
        messagebox.showinfo("Receiver access", "Run this command in your terminal, then reconnect the receiver:\nsh " + repr(str(helper)))

    def clear(self, title, text):
        self.stop_monitor()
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
        ttk.Checkbutton(self.body, text="Include experimental Logi Bolt pairing", variable=self.allow_bolt).pack(anchor="w")
        self.controls(back=False)

    def back(self):
        if self.busy: return
        if self.page == "prepare":
            self.choose(self.receivers)
        else:
            self.welcome()

    def next(self):
        if self.busy: return
        if self.page == "welcome" or self.page == "retry":
            self.scan()
        elif self.page == "select":
            self.prepare_pair()
        elif self.page == "prepare":
            self.start_pair()
        elif self.page == "test":
            if self.works.get() == "no":
                self.page = "retry"
                self.clear("Try again", "The receiver reported a pairing, but the device did not pass your test. Check Advanced to see the current pairings, or click Retry to find your receiver again. No device will be removed automatically.")
                self.controls("Retry")
                return
            if self.works.get() != "yes": return
            self.page = "finish"
            self.clear("Setup complete", "Your device is paired and you confirmed that it works. Click Finish to close DK Universal Unifier, or add another compatible device.")
            ttk.Button(self.body, text="Pair Another Device...", command=self.scan).pack(anchor="w", pady=8)
            self.controls("Finish", back=False, advanced=True)
        elif self.page == "finish":
            self.root.destroy()

    def run_read(self, command, event, timeout):
        self.busy = True
        def work():
            try:
                p = subprocess.run([engine_path(), command], capture_output=True, text=True, timeout=timeout, **engine_options())
                if p.returncode: raise RuntimeError(p.stderr.strip() or "Receiver engine failed.")
                data = json.loads(p.stdout)
                if not isinstance(data, list): raise ValueError("Invalid receiver response")
                self.events.put((event, data))
            except Exception as e:
                self.events.put(("read_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def scan(self, preferred=None):
        self.preferred_receiver = preferred
        self.page = "scan"
        self.clear("Finding your receiver", "Please leave your USB receiver connected.")
        self.controls(enabled=False, back=False, advanced=False)
        self.busy = True
        allow_bolt = self.allow_bolt.get()
        def work():
            try:
                def read(command, timeout):
                    p = subprocess.run([engine_path(), command], capture_output=True, text=True, timeout=timeout, **engine_options())
                    if p.returncode: raise RuntimeError(p.stderr.strip() or "Receiver engine failed.")
                    data = json.loads(p.stdout)
                    if not isinstance(data, list): raise ValueError("Invalid receiver response")
                    return data
                receivers = read("list", 25)
                try:
                    inventory = read("inventory", 50)
                except Exception:
                    inventory = None
                try:
                    status = read("receiver-status", 65)
                except Exception:
                    status = None
                self.events.put(("receivers", receiver_choices(receivers, inventory, status, allow_bolt)))
            except Exception as e:
                self.events.put(("read_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def choose(self, data):
        self.receivers = data
        self.page = "select"
        if not self.receivers:
            self.page = "retry"
            self.clear("No usable receiver found", "Connect a Logitech Unifying receiver or enable experimental Bolt pairing from Welcome. Check that receiver access is permitted.")
            self.controls("Retry")
            if permission_helper():
                ttk.Button(self.body, text="Enable Receiver Access...", command=self.enable_access).pack(anchor="w", pady=8)
            return
        self.clear("Select your receiver", "Select the receiver you wish to use. Only the selected receiver will be opened for pairing.")
        choices = ttk.Frame(self.body)
        choices.pack(fill="x")
        self.choice = tk.Listbox(choices, height=5, exportselection=False)
        self.choice.pack(side="top", fill="x")
        scroll = ttk.Scrollbar(choices, orient="horizontal", command=self.choice.xview)
        scroll.pack(fill="x")
        self.choice.configure(xscrollcommand=scroll.set)
        for r in self.receivers:
            self.choice.insert("end", r["label"])
        preferred = getattr(self,"preferred_receiver",None)
        self.preferred_receiver = None
        if preferred is not None:
            matches = [i for i,r in enumerate(self.receivers) if (r.get("product_id"),r.get("uid")) == preferred]
            if len(matches)==1:
                self.choice.selection_set(matches[0])
                self.choice.see(matches[0])
        elif len(self.receivers) == 1:
            self.choice.selection_set(0)
        self.controls(enabled=False)
        self.choice.bind("<<ListboxSelect>>", self.receiver_selection_changed)
        self.receiver_selection_changed()
        ttk.Label(self.body, text="To move a device, disconnect its original receiver first.", wraplength=540).pack(anchor="w", pady=8)

    def receiver_selection_changed(self, _=None):
        selection = self.choice.curselection()
        allowed = bool(selection) and not self.receivers[selection[0]].get("full")
        self.next_btn.configure(state="normal" if allowed else "disabled")

    def prepare_pair(self):
        selection = self.choice.curselection()
        if not selection: return
        self.selected = self.receivers[selection[0]]
        if self.selected.get("full"): return
        self.page = "prepare"
        bolt = self.selected.get("protocol") == "logitech_bolt"
        self.clear("Prepare your device", "Experimental Bolt pairing. Keep a working input device available. After discovery starts, put the new device into its pairing mode and select it by name." if bolt else "Switch the device you want to add OFF. Leave the selected receiver connected. If moving from another receiver, unplug the original receiver first. Keep another working input device available.")
        ttk.Label(self.body, text=self.selected["label"], wraplength=540).pack(anchor="w", pady=8)
        ttk.Label(self.body, text="Click Next to begin Bolt discovery." if bolt else "When ready, click Next. Do not switch the device on until instructed.", wraplength=540).pack(anchor="w", pady=8)
        self.controls(advanced=False)

    def start_pair(self):
        if self.selected is None: return
        self.page = "pair"
        bolt = self.selected.get("protocol") == "logitech_bolt"
        self.clear("Connect your device", "Experimental Bolt discovery. Select your own device only." if bolt else "Leave the new mouse or keyboard switched off. The wizard will tell you when to switch it on.")
        self.deadline = None
        self.status = tk.StringVar(value="Opening the receiver...")
        self.countdown = tk.StringVar(value="")
        ttk.Label(self.body, textvariable=self.status, wraplength=530, font=("TkDefaultFont", 12, "bold")).pack(anchor="w", pady=12)
        ttk.Label(self.body, textvariable=self.countdown).pack(anchor="w")
        self.controls(enabled=False, back=False, advanced=False)
        self.busy = True
        self.cancel_requested = False
        r = self.selected
        if bolt:
            self.bolt_ids = []
            self.bolt_list = tk.Listbox(self.body,height=4,exportselection=False)
            self.bolt_list.pack(fill="x")
            self.bolt_select = ttk.Button(self.body,text="Pair selected device",command=self.select_bolt,state="disabled")
            self.bolt_select.pack(anchor="w",pady=4)
            self.bolt_list.bind("<<ListboxSelect>>",lambda _: self.bolt_select.configure(state="normal" if self.bolt_list.curselection() and not self.cancel_requested else "disabled"))
        def work():
            paired = None
            error = None
            p = None
            try:
                # stdin remains open until cancellation, including when the GUI closes.
                args = [engine_path(), "pair-bolt" if bolt else "pair", str(r["product_id"]), r["uid"]]
                if bolt: args.append("--experimental")
                args.append("--confirm")
                p = subprocess.Popen(args,
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1, **engine_options())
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
                    elif msg.get("event") == "verifying": self.events.put(("verifying", None))
                    elif msg.get("event") in ("device_found","selected","passkey","selection_error"):
                        self.events.put(("bolt_"+msg["event"],msg))
                    elif msg.get("event") == "paired": paired = msg
                    elif msg.get("event") == "error": error = msg.get("message")
                code = p.wait()
                reader.join(timeout=1)
                if code or not isinstance(paired, dict) or type(paired.get("slot")) is not int:
                    raise RuntimeError(error or "".join(errs).strip() or "Pairing was not confirmed.")
                self.events.put(("paired", paired))
            except Exception as e:
                if p is not None and p.poll() is None:
                    # Cooperatively close the pairing session even on malformed output.
                    try: p.stdin.close()
                    except (OSError, ValueError): pass
                    # Continue draining output while the engine restores receiver state.
                    try: p.stdout.read()
                    except (OSError, ValueError): pass
                    p.wait()
                self.events.put(("pair_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def select_bolt(self):
        if self.cancel_requested or self.proc is None or self.proc.stdin is None: return
        selection = self.bolt_list.curselection()
        if not selection: return
        try:
            self.proc.stdin.write(selection_command(self.bolt_ids,selection[0]))
            self.proc.stdin.flush()
            self.bolt_list.configure(state="disabled")
            self.bolt_select.configure(state="disabled")
        except (OSError,ValueError):
            self.cancel_pair()

    def cancel_pair(self):
        self.cancel_requested = True
        self.deadline = None
        if hasattr(self, "countdown"): self.countdown.set("")
        if self.proc is not None and self.proc.stdin is not None:
            try: self.proc.stdin.close()
            except OSError: pass
        if self.page == "pair":
            self.status.set("Cancelling safely. Please keep the receiver connected.")
        self.cancel_btn.configure(state="disabled")

    def close(self):
        self.stop_monitor()
        if self.busy:
            self.closing = True
            if self.page == "pair": self.cancel_pair()
            else: self.cancel_btn.configure(state="disabled")
        else:
            self.root.destroy()

    def test_device(self, result):
        slot = result["slot"]
        self.slot = slot
        self.page = "test"
        self.clear("Test your device", "The receiver confirmed pairing in slot %d. Move your new mouse or type in the box using your new keyboard. Does it work?" % slot)
        verification = result.get("verification")
        if verification == "bolt_event_only":
            note = "Bolt receiver confirmed pairing. Persistent count verification was unavailable."
        elif verification == "count_verified":
            note = "Persistent receiver count increased by one."
        elif verification == "count_unexpected":
            note = "Receiver count did not increase as expected. Check Advanced before adding another device."
        else:
            note = "Persistent pairing count could not be verified. Check Advanced before retrying."
        ttk.Label(self.body, text=note, wraplength=530).pack(anchor="w", pady=(0, 5))
        ttk.Entry(self.body).pack(fill="x", pady=(0, 8))
        self.works = tk.StringVar(value="")
        def selected():
            self.next_btn.configure(state="normal", text="Retry >" if self.works.get() == "no" else "Next >")
        ttk.Radiobutton(self.body, text="Yes, the device is working", variable=self.works, value="yes", command=selected).pack(anchor="w")
        ttk.Radiobutton(self.body, text="No, not yet", variable=self.works, value="no", command=selected).pack(anchor="w")
        self.controls(enabled=False, back=False, advanced=False)

    def stop_monitor(self):
        self.monitor_enabled = False
        self.monitor_generation += 1
        if self.monitor_after is not None:
            self.root.after_cancel(self.monitor_after)
            self.monitor_after = None

    def read_presence(self):
        p = subprocess.run([engine_path(), "usb-presence"], capture_output=True, text=True, timeout=12, **engine_options())
        if p.returncode: raise RuntimeError("Receiver presence unavailable")
        return presence_signature(json.loads(p.stdout))

    def toggle_monitor(self):
        self.stop_monitor()
        self.monitor_enabled = self.monitor_var.get()
        if self.monitor_enabled:
            self.monitor_label.set("Monitoring receiver connections while this page is open.")
            self.schedule_monitor(0)
        else:
            self.monitor_label.set("Connection monitoring off. Refresh before making changes." if not self.presence.stale else "Snapshot may be outdated. Refresh before making changes.")

    def schedule_monitor(self, delay=5000):
        if self.monitor_enabled and self.page == "advanced" and not self.closing:
            self.monitor_after = self.root.after(delay, self.monitor_tick)

    def monitor_tick(self):
        self.monitor_after = None
        if not self.monitor_enabled or self.page != "advanced" or self.closing: return
        if self.busy or self.monitor_pending:
            self.schedule_monitor()
            return
        generation = self.monitor_generation
        self.monitor_pending = True
        def work():
            try: result = self.read_presence()
            except Exception: result = None
            self.events.put(("presence", (generation, result)))
        threading.Thread(target=work, daemon=True).start()

    def on_presence(self, data):
        self.monitor_pending = False
        generation, result = data
        if generation != self.monitor_generation or not self.monitor_enabled or self.page != "advanced" or self.busy: return
        if result is None: self.presence.failed()
        else: self.presence.update(result)
        if self.presence.stale:
            self.monitor_label.set("Receiver connection changed or could not be checked. Refresh required.")
            self.remove_button.configure(state="disabled")
        else:
            self.monitor_label.set("Receiver connections unchanged. Device battery/status requires Refresh.")
        self.schedule_monitor()

    def advanced(self):
        if self.busy: return
        self.page = "advanced"
        self.clear("Advanced receiver management", "Reading connected receivers and their paired devices...")
        self.controls(enabled=False, back=False, advanced=False)
        self.busy = True
        def work():
            def read(command, timeout):
                p = subprocess.run([engine_path(), command], capture_output=True, text=True, timeout=timeout, **engine_options())
                if p.returncode: raise RuntimeError(p.stderr.strip() or command + " failed")
                rows = json.loads(p.stdout)
                if not isinstance(rows,list): raise ValueError("Invalid receiver response")
                return rows
            try:
                try: before = self.read_presence()
                except Exception: before = None
                inventory = read("inventory",50)
                try: status = read("receiver-status",65)
                except Exception: status = None
                try: after = self.read_presence()
                except Exception: after = None
                baseline = before if before is not None and before == after else None
                self.events.put(("inventory",(merge_inventory(inventory,status),baseline)))
            except Exception as e: self.events.put(("read_error",str(e)))
        threading.Thread(target=work,daemon=True).start()

    def show_inventory(self, snapshot):
        data, baseline = snapshot
        self.presence = PresenceState(baseline)
        self.clear("Advanced receiver management", "Select a receiver or device to inspect its reported details.")
        self.inventory_snapshot = data
        pane = ttk.Panedwindow(self.body, orient="horizontal")
        pane.pack(fill="both", expand=True)
        tree = ttk.Treeview(pane, show="tree", selectmode="browse", height=6)
        detail = tk.Text(pane, width=28, height=7, wrap="word", relief="sunken")
        pane.add(tree, weight=1)
        pane.add(detail, weight=1)
        values = {}
        targets = {}
        receiver_targets = {}
        receiver_count = 0
        for item in data:
            r = item.get("receiver", {})
            receiver_count += 1
            node = tree.insert("", "end", text="%s (%s)" % (r.get("name") or "Receiver", r.get("unique_id") or receiver_count), open=True)
            paired = item.get("paired", [])
            values[node] = receiver_details(r, paired)
            if r.get("vendor_id")==1133 and r.get("product_id") in (0xc52b,0xc532) and r.get("unique_id"):
                receiver_targets[node]=(r["product_id"],r["unique_id"])
            for d in item.get("paired", []):
                name = device_label(d)
                child = tree.insert(node, "end", text="%s. %s%s" % (d.get("slot", "?"), name, " (stored)" if d.get("stored_only") else "" if d.get("online") else " (offline)"))
                if node in receiver_targets:
                    receiver_targets[child]=receiver_targets[node]
                if removal_arguments(r,d,data) is not None:
                    targets[child] = (r, d)
                values[child] = device_details(d)
        def select(_=None):
            detail.configure(state="normal")
            detail.delete("1.0", "end")
            key = tree.selection()
            detail.insert("end", values.get(key[0], "") if key else "")
            detail.configure(state="disabled")
            remove.configure(state="normal" if key and key[0] in targets and not self.presence.stale else "disabled")
        actions = ttk.Frame(self.body)
        actions.pack(fill="x", pady=5)
        ttk.Button(actions, text="Refresh", command=self.advanced).pack(side="left")
        ttk.Button(actions, text="Pair device...", command=lambda: self.scan(receiver_targets.get(tree.selection()[0]) if tree.selection() else None)).pack(side="left", padx=5)
        ttk.Button(actions, text="Health report...", command=self.health_report).pack(side="left", padx=5)
        remove = ttk.Button(actions, text="Unpair device...", state="disabled", command=lambda: self.remove_device(targets.get(tree.selection()[0]) if tree.selection() else None))
        remove.pack(side="right")
        self.remove_button = remove
        self.monitor_var = tk.BooleanVar(value=False)
        self.monitor_label = tk.StringVar(value="Connection monitoring off." if not self.presence.stale else "Snapshot may be outdated. Refresh before making changes.")
        tools = ttk.Frame(self.body)
        tools.pack(fill="x")
        ttk.Button(tools, text="Firmware Centre...", command=self.firmware_centre).pack(side="right")
        ttk.Checkbutton(tools, text="Monitor receiver connections", variable=self.monitor_var, command=self.toggle_monitor).pack(side="left")
        ttk.Label(self.body,textvariable=self.monitor_label,wraplength=530).pack(anchor="w")
        tree.bind("<<TreeviewSelect>>", select)
        if tree.get_children(): tree.selection_set(tree.get_children()[0])
        select()
        self.controls(enabled=False, back=True, advanced=False)

    def firmware_centre(self):
        if self.busy: return
        dialog = tk.Toplevel(self.root)
        dialog.title("DK Firmware Centre")
        dialog.geometry("650x440")
        dialog.transient(self.root)
        text = tk.Text(dialog, wrap="word", padx=10, pady=10)
        text.pack(fill="both", expand=True)
        report = firmware_report(self.inventory_snapshot, self.presence.stale or not self.monitor_enabled)
        text.insert("1.0", report)
        text.configure(state="disabled")
        footer = ttk.Frame(dialog, padding=8)
        footer.pack(fill="x")
        def copy():
            dialog.clipboard_clear()
            dialog.clipboard_append(report)
        def import_diagnostics():
            name = filedialog.askopenfilename(parent=dialog, title="Import existing fwupd diagnostics", filetypes=[("JSON files","*.json"),("All files","*")])
            if not name: return
            try:
                imported = render_fwupd(read_export(name))
            except (OSError,ValueError,RecursionError):
                messagebox.showerror("Firmware Centre", "Unable to read a supported fwupd JSON export.", parent=dialog)
                return
            window = tk.Toplevel(dialog)
            window.title("Imported firmware diagnostics")
            window.geometry("650x440")
            window.transient(dialog)
            view = tk.Text(window, wrap="word", padx=10, pady=10)
            view.pack(fill="both", expand=True)
            view.insert("1.0", imported)
            view.configure(state="disabled")
            ttk.Button(window, text="Close", command=window.destroy).pack(pady=5)
        ttk.Button(footer, text="Copy report", command=copy).pack(side="left")
        ttk.Button(footer, text="Import fwupd JSON...", command=import_diagnostics).pack(side="left", padx=5)
        ttk.Button(footer, text="Firmware Workbench...", command=lambda: open_workbench(dialog)).pack(side="left", padx=5)
        ttk.Button(footer, text="Close", command=dialog.destroy).pack(side="right")

    def health_report(self):
        if self.busy: return
        try:
            version = engine_version()
        except Exception:
            version = "Unavailable"
        report = build_health_report(self.inventory_snapshot, version, platform.system(), platform.machine())
        dialog = tk.Toplevel(self.root)
        dialog.title("Receiver health report")
        dialog.geometry("650x440")
        dialog.transient(self.root)
        text = tk.Text(dialog, wrap="word", padx=10, pady=10)
        text.pack(fill="both", expand=True)
        text.insert("1.0", report)
        text.configure(state="disabled")
        footer = ttk.Frame(dialog, padding=8)
        footer.pack(fill="x")
        def copy():
            dialog.clipboard_clear()
            dialog.clipboard_append(report)
        def save():
            name = filedialog.asksaveasfilename(parent=dialog, defaultextension=".txt", initialfile="DK-receiver-health.txt", filetypes=[("Text report", "*.txt")])
            if name:
                try: Path(name).write_text(report, encoding="utf-8")
                except OSError as e: messagebox.showerror("Save report", str(e), parent=dialog)
        ttk.Button(footer, text="Copy", command=copy).pack(side="left")
        ttk.Button(footer, text="Save...", command=save).pack(side="left", padx=5)
        ttk.Button(footer, text="Close", command=dialog.destroy).pack(side="right")

    def remove_device(self, target):
        if self.busy or not target or self.presence.stale: return
        r, d = target
        args = removal_arguments(r,d,self.inventory_snapshot)
        if args is None: return
        name = device_label(d)
        if not messagebox.askyesno("Unpair device", "Remove %s from receiver %s, slot %s?\n\nIt will stop working through this receiver. Make sure another keyboard or mouse is available. This cannot be undone without pairing again." % (name, r["unique_id"], d["slot"]), default="no"):
            return
        if self.presence.stale: return
        self.page = "unpair"
        self.clear("Removing device", "Please keep the receiver connected while the selected slot is removed.")
        self.controls(enabled=False, back=False, advanced=False)
        self.busy = True
        def work():
            try:
                p = subprocess.run([engine_path(), *args], capture_output=True, text=True, timeout=180, **engine_options())
                if p.returncode: raise RuntimeError(p.stderr.strip() or "Removal could not be verified. Refresh Advanced before retrying.")
                self.events.put(("unpaired", name))
            except Exception as e: self.events.put(("unpair_error", str(e)))
        threading.Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            while True:
                event, data = self.events.get_nowait()
                if event == "presence":
                    self.on_presence(data)
                elif event == "process":
                    self.proc = data
                    if self.cancel_requested or self.closing: self.cancel_pair()
                elif event == "searching":
                    if not self.cancel_requested:
                        if self.selected.get("protocol") == "logitech_bolt":
                            self.status.set("Put your new Bolt device into pairing mode. Select it when discovered.")
                        else:
                            self.status.set("Switch your device ON now.")
                        self.deadline = time.monotonic() + 30
                elif event.startswith("bolt_"):
                    if self.cancel_requested or self.closing: continue
                    if event == "bolt_device_found":
                        if data.get("id") not in self.bolt_ids:
                            self.bolt_ids.append(data["id"])
                            self.bolt_list.insert("end",data.get("name") or "Unnamed Bolt device")
                    elif event == "bolt_selected":
                        self.deadline = None
                        self.countdown.set("")
                        self.status.set("Waiting for authentication on the selected device...")
                    elif event == "bolt_passkey":
                        try: self.status.set(passkey_instructions(data))
                        except ValueError: self.cancel_pair()
                    elif event == "bolt_selection_error":
                        self.status.set("Selection was not accepted. Cancel and restart discovery.")
                elif event == "verifying":
                    self.deadline = None
                    self.countdown.set("")
                    self.status.set("Pairing reported. Checking persistent receiver count...")
                else:
                    self.busy = False
                    self.deadline = None
                    self.proc = None
                    self.cancel_btn.configure(state="normal")
                    if self.closing:
                        self.root.destroy()
                        return
                    if event == "receivers": self.choose(data)
                    elif event == "inventory": self.show_inventory(data)
                    elif event == "paired": self.test_device(data)
                    elif event == "unpaired":
                        messagebox.showinfo("Device removed", data + " was removed and the slot was verified.")
                        self.advanced()
                    elif event == "unpair_error":
                        messagebox.showwarning("Check receiver", str(data))
                        self.advanced()
                    else:
                        self.page = "retry"
                        self.clear("Unable to complete setup", pairing_message(str(data)))
                        self.controls("Retry")
                        if permission_helper() and ("permission denied" in str(data).lower() or "os error 13" in str(data).lower()):
                            ttk.Button(self.body, text="Enable Receiver Access...", command=self.enable_access).pack(anchor="w", pady=8)
        except queue.Empty:
            pass
        if self.deadline is not None and self.page == "pair":
            left = max(0, int(self.deadline - time.monotonic() + 0.999))
            self.countdown.set("About %d seconds remaining" % left if left else "Waiting for receiver confirmation...")
        self.root.after(80, self.poll)

if __name__ == "__main__":
    if "--self-test" in sys.argv:
        # Packaging smoke test; never opens a receiver or modifies hardware.
        engine_version()
        interpreter = tk.Tcl()
        assert interpreter.eval("info patchlevel")
        sys.exit(0)
    root = tk.Tk()
    Wizard(root)
    root.mainloop()
