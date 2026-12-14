"""Linux-first, portable, offline compilation orchestration.

No system install, network dependency resolution, receiver access or updates.
Toolchain preparation is a distinct producer operation.
"""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile

REQUIRED_TOOLS=("python3","cargo","rustc","cc","ar")

def native_target():
    if platform.system()!="Linux" or platform.machine().lower() not in ("x86_64","amd64"):
        raise RuntimeError("This Builder revision supports Linux x86-64 only.")
    return "linux-x86_64"

def metadata(root):
    root=Path(root)
    data=json.loads((root/"BUILDER-MANIFEST.json").read_text(encoding="utf-8"))
    if data.get("schema")!=1 or data.get("target")!=native_target():
        raise ValueError("Wrong Builder format or platform")
    if not re.fullmatch(r"\d+\.\d+\.\d+",data.get("version","")) or not re.fullmatch(r"[0-9a-f]{40}",data.get("commit","")):
        raise ValueError("Invalid source identity")
    if (root/"source/VERSION").read_text().strip()!=data["version"]:
        raise ValueError("Source version mismatch")
    for name in REQUIRED_TOOLS:
        path=root/"toolchain/bin"/name
        if not path.is_file() or not os.access(path,os.X_OK):
            raise RuntimeError("Missing bundled toolchain component: "+name)
    for path in ("Cargo.lock",".cargo/config.toml","vendor-crates","packaging/build_portable.py"):
        if not (root/"source"/path).exists():
            raise RuntimeError("Missing offline source component: "+path)
    return data

def build_environment(toolchain,work):
    bins=toolchain/"bin"
    # Keep display, locale and user-session environment, but do not inherit
    # compiler overrides, user Cargo settings, Python import paths or proxies.
    keys=("DISPLAY","WAYLAND_DISPLAY","XAUTHORITY","XDG_RUNTIME_DIR","LANG","LC_ALL","LC_CTYPE","TZ")
    env={k:os.environ[k] for k in keys if k in os.environ}
    for folder in ("home","cargo","cache","tmp"):
        (work/folder).mkdir()
    env.update({"PATH":str(bins),"HOME":str(work/"home"),
                "CARGO_HOME":str(work/"cargo"),"XDG_CACHE_HOME":str(work/"cache"),
                "TMPDIR":str(work/"tmp"),"CARGO_NET_OFFLINE":"true",
                "CARGO_TARGET_X86_64_UNKNOWN_LINUX_GNU_LINKER":str(bins/"cc"),
                "RUSTC":str(bins/"rustc"),"CC":str(bins/"cc"),"AR":str(bins/"ar"),
                "PYTHONNOUSERSITE":"1"})
    return env

def build(root,output,log=print):
    root=Path(root).resolve()
    info=metadata(root)
    output=Path(output).resolve()
    if output.exists():
        raise FileExistsError("Output already exists; choose a new folder: "+str(output))
    if output.is_relative_to(root/"source") or output.is_relative_to(root/"toolchain"):
        raise ValueError("Choose an output outside the compiler/source payload")
    output.parent.mkdir(parents=True,exist_ok=True)
    toolchain=root/"toolchain"
    # Stage beside destination so publishing the finished folder is atomic.
    with tempfile.TemporaryDirectory(prefix=".dk-build-",dir=output.parent) as folder:
        work=Path(folder)
        source=work/"source"
        shutil.copytree(root/"source",source,symlinks=True)
        env=build_environment(toolchain,work)
        args=[str(toolchain/"bin/python3"),"-I",str(source/"packaging/build_portable.py"),
              "--offline-source-commit",info["commit"],"--output",str(work/"dist")]
        # -I deliberately removes script directory from imports; explicitly
        # enter the trusted packaging directory in the child interpreter.
        args=[str(toolchain/"bin/python3"),"-I","-c",
              "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_path(sys.argv.pop(1),run_name='__main__')",
              str(source/"packaging"),str(source/"packaging/build_portable.py"),
              "--offline-source-commit",info["commit"],"--output",str(work/"dist")]
        log("Compiling "+info["version"]+" for "+info["target"]+" using bundled tools only.")
        with subprocess.Popen(args,cwd=source,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,encoding="utf-8",errors="replace") as process:
            for line in process.stdout:
                log(line.rstrip())
            if process.wait():
                raise RuntimeError("Compilation or verification failed; no application published.")
        stage=work/"dist/native"/info["target"]
        if not (stage/"DKUniversalUnifier").is_file() or not (stage/"dkunifier").is_file():
            raise RuntimeError("Native executables missing")
        if (stage/"VERSION").read_text().strip()!=info["version"]:
            raise RuntimeError("Output version mismatch")
        if output.exists():
            raise FileExistsError("Destination appeared during compilation")
        stage.rename(output)
    log("Complete: "+str(output/"DKUniversalUnifier"))
    return output/"DKUniversalUnifier"
