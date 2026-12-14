#!/usr/bin/env python3
"""Native-host portable bundle builder. No system changes, no publication."""
import argparse
import hashlib
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
NAME = "DKUniversalUnifier"
def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kwargs)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    system = platform.system().lower()
    if system not in ("windows", "linux"):
        parser.error("This build supports native Windows and Linux hosts. macOS packaging is pending.")
    version = (ROOT / "VERSION").read_text().strip()
    if not all(p.isdigit() for p in version.split(".")) or len(version.split(".")) != 3:
        raise RuntimeError("Invalid VERSION")
    suffix = ".exe" if system == "windows" else ""
    app = NAME + suffix
    engine = "dkunifier" + suffix
    cargo = shutil.which("cargo")
    if not cargo:
        raise RuntimeError("Install the Rust toolchain before building.")
    try:
        pyinstaller_version = importlib.metadata.version("pyinstaller")
    except importlib.metadata.PackageNotFoundError:
        raise RuntimeError("Install packaging/requirements-build.txt in the build environment first.")
    # Build only the DK CLI, never the OpenLogi application or agent.
    run([cargo, "test", "-p", "dk-unifier-core"])
    run([sys.executable, "-m", "unittest", "discover", "-s", "desktop", "-p", "test_*.py"])
    run([sys.executable, "-m", "py_compile", "desktop/unifier.py", "desktop/receiver_model.py"])
    run([cargo, "build", "--release", "-p", "dk-unifier-cli"], env={**os.environ, "CARGO_TARGET_DIR": str(ROOT / "target")})
    engine_src = ROOT / "target" / "release" / engine
    expected = "DK Universal Unifier " + version
    output = run([engine_src, "--version"], capture_output=True, text=True).stdout.strip()
    if output != expected:
        raise RuntimeError("Engine version mismatch: " + output)
    dist = args.output.resolve()
    dist.mkdir(parents=True, exist_ok=True)
    machine = platform.machine().lower().replace("amd64", "x86_64").replace("aarch64", "arm64")
    label = "DK-Universal-Unifier-" + version + "-" + system + "-" + machine
    with tempfile.TemporaryDirectory(prefix="dk-unifier-build-") as temp:
        tmp = Path(temp)
        run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
             "--name", NAME, "--distpath", tmp / "dist", "--workpath", tmp / "work",
             "--specpath", tmp, ROOT / "desktop" / "unifier.py"])
        bundle = tmp / "dist" / NAME
        shutil.copy2(engine_src, bundle / engine)
        shutil.copytree(ROOT / "third_party", bundle / "third_party")
        shutil.copy2(ROOT / "VERSION", bundle / "VERSION")
        shutil.copy2(ROOT / "docs" / "PORTABLE-TEST.md", bundle / "PORTABLE-TEST.md")
        if system == "linux":
            shutil.copytree(ROOT / "packaging" / "linux", bundle / "packaging" / "linux")
            shutil.copy2(ROOT / "packaging" / "linux" / "Launch-DK-Unifier.sh", bundle / "Launch-DK-Unifier.sh")
            (bundle / "Launch-DK-Unifier.sh").chmod(0o755)
        # This is a provisional build inventory, not a full license audit.
        (bundle / "BUILD-INFO.txt").write_text(
            expected + "\n" + system + " " + machine + "\nPython " + platform.python_version()
            + "\nPyInstaller " + pyinstaller_version + "\nExperimental test build; not a public release.\n", encoding="utf-8")
        # Verify bundled executable and engine, without any hardware writes.
        run([bundle / app, "--self-test"], timeout=60)
        run([bundle / engine, "--version"], timeout=15)
        archive = Path(shutil.make_archive(str(dist / label), "zip" if system == "windows" else "gztar",
                                           root_dir=bundle.parent, base_dir=bundle.name))
        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        archive.with_name(archive.name + ".sha256").write_text(digest + "  " + archive.name + "\n", encoding="utf-8")
        print("Built local test archive:", archive)

if __name__ == "__main__":
    main()
