#!/usr/bin/env python3
"""Native-host portable bundle builder. No system changes, no publication."""
import argparse
import hashlib
import json
import importlib.metadata
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from universal_bundle import write_manifest, host_target
from native_icons import create_icons, windows_version_info

ROOT = Path(__file__).resolve().parent.parent
NAME = "DKUniversalUnifier"
def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kwargs)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument('--offline-source-commit', help='Build an exported, vendored source tree without Git or network dependency resolution')
    args = parser.parse_args()
    system = platform.system().lower()
    if system not in ("windows", "linux", "darwin"):
        parser.error("Native packaging is implemented for Windows, Linux and macOS.")
    target = host_target()
    version = (ROOT / "VERSION").read_text().strip()
    if not all(p.isdigit() for p in version.split(".")) or len(version.split(".")) != 3:
        raise RuntimeError("Invalid VERSION")
    offline = args.offline_source_commit is not None
    if offline:
        import re
        source_commit = args.offline_source_commit
        if not re.fullmatch(r"[0-9a-f]{40}", source_commit):
            raise RuntimeError("Invalid exported source commit")
        if not (ROOT/"Cargo.lock").is_file() or not (ROOT/".cargo/config.toml").is_file() or not (ROOT/"vendor-crates").is_dir():
            raise RuntimeError("Offline source requires locked, vendored Cargo dependencies")
        os.environ["CARGO_NET_OFFLINE"]="true"
    else:
        source_commit = run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip():
            raise RuntimeError("Build from a clean committed source tree.")
    cargo_flags = ["--offline", "--locked"] if offline else []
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
    run([cargo, "test", "--workspace", *cargo_flags])
    run([sys.executable, "-m", "unittest", "discover", "-s", "packaging", "-p", "test_*.py"])
    run([sys.executable, "-m", "unittest", "discover", "-s", "desktop", "-p", "test_*.py"])
    run([sys.executable, "-m", "compileall", "-q", "desktop", "packaging"])
    run([cargo, "build", "--release", "-p", "dk-unifier-cli", *cargo_flags], env={**os.environ, "CARGO_TARGET_DIR": str(ROOT / "target")})
    engine_src = ROOT / "target" / "release" / engine
    expected = "DK Universal Unifier " + version
    output = run([engine_src, "--version"], capture_output=True, text=True).stdout.strip()
    if output != expected:
        raise RuntimeError("Engine version mismatch: " + output)
    descriptor = json.loads(run([engine_src, "capabilities"], capture_output=True, text=True).stdout)
    if descriptor.get("schema") != 1 or descriptor.get("version") != version or descriptor.get("tool_id") != "org.dksoftworks.dkuniversalunifier":
        raise RuntimeError("Invalid Arsenal capability descriptor")
    dist = args.output.resolve()
    dist.mkdir(parents=True, exist_ok=True)
    label = "DK-Universal-Unifier-" + version + "-" + target
    with tempfile.TemporaryDirectory(prefix="dk-unifier-build-") as temp:
        tmp = Path(temp)
        icons = create_icons(tmp / "icons")
        options = []
        if system == "windows":
            options = ["--icon", icons["ico"], "--version-file", windows_version_info(tmp/"version.txt",version)]
        elif system == "darwin":
            options = ["--icon", icons["icns"], "--osx-bundle-identifier", "org.dksoftworks.dkuniversalunifier"]
        run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
             "--name", NAME, "--distpath", tmp / "dist", "--workpath", tmp / "work",
             "--specpath", tmp, *options, ROOT / "desktop" / "unifier.py"])
        bundle = tmp / "dist" / NAME
        if system == "darwin":
            mac_app = tmp / "dist" / (NAME + ".app")
            bundle = tmp / "native-stage"
            bundle.mkdir()
            shutil.move(str(mac_app), str(bundle / mac_app.name))
            native_dir = bundle / mac_app.name / "Contents" / "MacOS"
        else:
            native_dir = bundle
        shutil.copy2(engine_src, native_dir / engine)
        shutil.copytree(ROOT / "third_party", bundle / "third_party")
        shutil.copytree(ROOT / "assets", bundle / "assets")
        shutil.copy2(icons["png"], bundle / "assets" / "dkuniversalunifier.png")
        shutil.copy2(ROOT / "VERSION", bundle / "VERSION")
        (bundle / "ARSENAL-TOOL.json").write_text(json.dumps(descriptor, indent=2)+"\n", encoding="utf-8")
        shutil.copy2(ROOT / "docs" / "PORTABLE-TEST.md", bundle / "PORTABLE-TEST.md")
        if system == "linux":
            shutil.copytree(ROOT / "packaging" / "linux", bundle / "packaging" / "linux")
            shutil.copy2(ROOT / "packaging" / "linux" / "Launch-DK-Unifier.sh", bundle / "Launch-DK-Unifier.sh")
            (bundle / "Launch-DK-Unifier.sh").chmod(0o755)
        # This is a provisional build inventory, not a full license audit.
        (bundle / "BUILD-INFO.txt").write_text(
            expected + "\n" + target + "\nPython " + platform.python_version()
            + "\nPyInstaller " + pyinstaller_version + "\nExperimental test build; not a public release.\n", encoding="utf-8")
        # Verify bundled executable and engine, without any hardware writes.
        if system == "darwin":
            # Local development signature only; Developer ID signing/notarization is a release gate.
            run(["codesign", "--force", "--deep", "--sign", "-", bundle / (NAME + ".app")])
            run(["codesign", "--verify", "--deep", "--strict", bundle / (NAME + ".app")])
        run([native_dir / app, "--self-test"], timeout=60)
        actual = run([native_dir / engine, "--version"], timeout=15, capture_output=True, text=True).stdout.strip()
        if actual != expected: raise RuntimeError("Bundled engine version mismatch")
        if system == "windows":
            shutil.copy2(ROOT / "docs" / "WINDOWS-TEST.txt", bundle / "START-HERE.txt")
        write_manifest(bundle, target, version, source_commit)
        stage = dist / "native" / target
        stage.parent.mkdir(parents=True, exist_ok=True)
        if stage.exists():
            raise RuntimeError("Native stage already exists; move it aside before rebuilding: " + str(stage))
        shutil.copytree(bundle, stage, symlinks=True)
        archive = Path(shutil.make_archive(str(dist / label), "gztar", root_dir=stage.parent, base_dir=stage.name))
        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        archive.with_name(archive.name + ".sha256").write_text(digest + "  " + archive.name + "\n", encoding="utf-8")
        print("Built local test archive:", archive)

if __name__ == "__main__":
    main()
