#!/usr/bin/env python3
"""Producer-side package assembler; not run by end users.

A relocatable, redistributable Linux x86-64 toolchain prefix must be provided.
Downloads and dependency vendoring occur here, never on the user's machine.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import os
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"builder"))
from builder_core import REQUIRED_TOOLS,native_target,metadata

def run(args,**kw):
    return subprocess.run([str(a) for a in args],check=True,**kw)

def validate_tree(root):
    for p in root.rglob("*"):
        if p.is_symlink() and (os.path.isabs(os.readlink(p)) or not p.resolve().is_relative_to(root.resolve()) or not p.exists()):
            raise ValueError("Nonportable toolchain symlink: "+str(p))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--toolchain",type=Path,required=True,
                   help="Relocatable prefix: bin/python3,cargo,rustc,cc,ar; Tk, PyInstaller, Pillow, linker/sysroot, license notices")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--verify",action="store_true",help="Compile the exported payload with the bundled tools before publishing")
    a=p.parse_args()
    target=native_target()
    prefix=a.toolchain.resolve()
    output=a.output.resolve()
    if output.exists():raise FileExistsError(output)
    for name in REQUIRED_TOOLS:
        if not os.access(prefix/"bin"/name,os.X_OK):raise ValueError("Missing "+name)
    if not (prefix/"licenses").is_dir():raise ValueError("Provide upstream toolchain license notices in licenses/")
    validate_tree(prefix)
    commit=run(["git","rev-parse","HEAD"],cwd=ROOT,capture_output=True,text=True).stdout.strip()
    if run(["git","status","--porcelain","--untracked-files=no"],cwd=ROOT,capture_output=True,text=True).stdout.strip():
        raise RuntimeError("Prepare from clean committed source")
    version=(ROOT/"VERSION").read_text().strip()
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".dk-builder-",dir=output.parent) as work:
        work=Path(work);stage=work/"DK Universal Builder"
        stage.mkdir()
        source=stage/"source";source.mkdir()
        archive=work/"source.tar"
        run(["git","archive","--format=tar","--output",archive,commit],cwd=ROOT)
        with tarfile.open(archive) as t:t.extractall(source,filter="data")
        shutil.copytree(prefix,stage/"toolchain",symlinks=True)
        shutil.copytree(source/"builder",stage/"builder")
        env=dict(os.environ)
        env["PATH"]=str(prefix/"bin")+os.pathsep+env.get("PATH","")
        env["RUSTC"]=str(prefix/"bin/rustc")
        env.pop("CARGO_NET_OFFLINE",None)
        run([prefix/"bin/cargo","generate-lockfile"],cwd=source,env=env)
        config=run([prefix/"bin/cargo","vendor","--locked","--versioned-dirs","vendor-crates"],
                   cwd=source,env=env,capture_output=True,text=True).stdout
        (source/".cargo").mkdir(exist_ok=True)
        (source/".cargo/config.toml").write_text(config+"\n[net]\noffline = true\n",encoding="utf-8")
        validate_tree(source)
        run(["cc","-O2","-Wall","-Wextra",source/"builder/compile_launcher.c","-o",stage/"Compile"],cwd=ROOT)
        (stage/"BUILDER-MANIFEST.json").write_text(json.dumps({"schema":1,"target":target,"version":version,"commit":commit},indent=2)+"\n")
        shutil.copy2(source/"docs/UNIVERSAL-BUILDER.md",stage/"START-HERE.md")
        metadata(stage)
        if a.verify:
            run([stage/"Compile","--build","--output",work/"test-output"],cwd=stage)
        stage.rename(output)
    print("Prepared:",output)
    if not a.verify:print("Not verified; run Compile on an offline clean test system before release.")

if __name__=="__main__":main()
