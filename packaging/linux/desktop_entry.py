#!/usr/bin/env python3
"""Explicit per-user Linux desktop entry, never run automatically."""
import argparse
import os
from pathlib import Path
import shutil
import sys

def desktop_quote(value):
    # Desktop Entry Exec escaping: percent is a field-code introducer.
    if any(c in value for c in "\r\n\0"):
        raise ValueError("Invalid desktop path")
    return '"' + value.replace("\\","\\\\").replace('"','\\"').replace("$","\\$").replace("`","\\`").replace("%","%%") + '"'

def entry_text(executable):
    return "[Desktop Entry]\nType=Application\nName=DK Universal Unifier\nComment=Wireless receiver setup\nExec="+desktop_quote(str(executable))+"\nIcon=org.dksoftworks.dkuniversalunifier\nTerminal=false\nCategories=Settings;HardwareSettings;\n"

def main():
    if not sys.platform.startswith("linux"): raise SystemExit("Linux only")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--remove",action="store_true")
    args=p.parse_args()
    bundle=Path(__file__).resolve().parents[2]
    data=Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    entry=data/"applications/org.dksoftworks.dkuniversalunifier.desktop"
    icon=data/"icons/hicolor/scalable/apps/org.dksoftworks.dkuniversalunifier.svg"
    if args.remove:
        entry.unlink(missing_ok=True)
        icon.unlink(missing_ok=True)
        return
    exe=bundle/"DKUniversalUnifier"
    source=bundle/"assets/dkuniversalunifier.svg"
    if not exe.is_file() or not source.is_file(): raise SystemExit("Keep the extracted native bundle intact.")
    entry.parent.mkdir(parents=True,exist_ok=True)
    icon.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source,icon)
    entry.write_text(entry_text(exe),encoding="utf-8")
    print("Desktop menu entry created for the current user; no background service.")
if __name__=="__main__": main()
