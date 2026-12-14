"""Native stage manifest and universal assembly; standard-library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import zipfile
from native_format import check_native

MANIFEST = "NATIVE-MANIFEST.json"
# First release target matrix. ARM64 Windows and Linux can be staged and
# promoted after their native toolchains and hardware have been validated.
REQUIRED = frozenset({"windows-x86_64", "linux-x86_64", "macos-x86_64", "macos-arm64"})
OPTIONAL = frozenset({"windows-arm64", "linux-arm64"})
TARGETS = REQUIRED | OPTIONAL
FOLDERS = {"windows":"Windows", "linux":"Linux", "macos":"macOS"}

def host_target():
    os_name = {"Windows":"windows", "Linux":"linux", "Darwin":"macos"}.get(platform.system())
    arch = {"amd64":"x86_64", "x86_64":"x86_64", "aarch64":"arm64", "arm64":"arm64"}.get(platform.machine().lower())
    target = "%s-%s" % (os_name, arch)
    if target not in TARGETS:
        raise ValueError("Unsupported native build host: " + target)
    return target

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def file_records(root, target=None):
    root = root.resolve()
    records = []
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in sorted(dirs + files):
            path = Path(parent) / name
            rel = path.relative_to(root).as_posix()
            if rel == MANIFEST:
                continue
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                link = os.readlink(path)
                if os.path.isabs(link) or not path.resolve().is_relative_to(root) or not path.exists():
                    raise ValueError("Unsafe or broken bundle symlink: " + rel)
                records.append({"path":rel,"kind":"link","target":link})
            elif stat.S_ISREG(mode):
                # Windows has no POSIX execute bit. Normalize only Windows stages
                # so their manifest survives transfer to the Unix assembler.
                executable=False if target and target.startswith("windows-") else bool(mode & 0o111)
                records.append({"path":rel,"kind":"file","sha256":digest(path),"executable":executable})
            elif not stat.S_ISDIR(mode):
                raise ValueError("Unsupported bundle entry: " + rel)
    return sorted(records, key=lambda r:r["path"])

def launcher(target):
    if target.startswith("windows-"):
        return "DKUniversalUnifier.exe"
    if target.startswith("macos-"):
        return "DKUniversalUnifier.app/Contents/MacOS/DKUniversalUnifier"
    return "DKUniversalUnifier"

def engine(target):
    if target.startswith("windows-"):
        return "dkunifier.exe"
    if target.startswith("macos-"):
        return "DKUniversalUnifier.app/Contents/MacOS/dkunifier"
    return "dkunifier"

def write_manifest(root, target, version, commit):
    if target not in TARGETS or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Invalid stage identity")
    for entry in (launcher(target), engine(target)):
        if not (root / entry).is_file():
            raise ValueError("Missing native executable: " + entry)
        check_native(root / entry, target)
        if not target.startswith("windows-") and not ((root / entry).stat().st_mode & 0o111):
            raise ValueError("Missing executable permission: " + entry)
    data = {"schema":1,"target":target,"version":version,"commit":commit,"files":file_records(root,target)}
    (root / MANIFEST).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

def validate_stage(root):
    data = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if data.get("schema") != 1 or data.get("target") not in TARGETS:
        raise ValueError("Invalid native manifest: " + str(root))
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", data.get("version","")) or not re.fullmatch(r"[0-9a-f]{40}", data.get("commit","")):
        raise ValueError("Invalid native identity: " + str(root))
    if data["files"] != file_records(root,data["target"]):
        raise ValueError("Native stage changed after build: " + str(root))
    for entry in (launcher(data["target"]), engine(data["target"])):
        if not (root / entry).is_file():
            raise ValueError("Native stage missing executable: " + entry)
        check_native(root / entry, data["target"])
        if not data["target"].startswith("windows-") and not ((root / entry).stat().st_mode & 0o111):
            raise ValueError("Missing executable permission: " + entry)
    return data

def add_entry(z, path, name):
    if path.is_symlink():
        info = zipfile.ZipInfo(name)
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        z.writestr(info, os.readlink(path).encode("utf-8"))
    else:
        z.write(path, name)

def assemble(stages, output):
    by_target = {}
    for root in stages:
        data = validate_stage(root)
        target = data["target"]
        if target in by_target:
            raise ValueError("Duplicate target " + target)
        by_target[target] = (root, data)
    missing = REQUIRED - by_target.keys()
    if missing:
        raise ValueError("Universal archive incomplete; missing " + ", ".join(sorted(missing)))
    versions = {(d["version"], d["commit"]) for _, d in by_target.values()}
    if len(versions) != 1:
        raise ValueError("Every native stage must use the same version and Git commit")
    version, commit = versions.pop()
    prefix = "DK Universal Unifier/"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / ("DK-Universal-Unifier-" + version + "-Universal.zip")
    if archive.exists():
        raise FileExistsError(archive)
    temporary = archive.with_suffix(".zip.partial")
    try:
        with zipfile.ZipFile(temporary,"w",compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
            z.writestr(prefix+"VERSION",version+"\n")
            z.writestr(prefix+"RELEASE-MANIFEST.json",json.dumps({"version":version,"commit":commit,"targets":sorted(by_target),"status":"experimental; hardware and clean-system acceptance pending"},indent=2))
            z.writestr(prefix+"START-HERE.txt","Open your operating system folder, then your CPU architecture. Windows: DKUniversalUnifier.exe. macOS: DKUniversalUnifier.app. Linux: DKUniversalUnifier or Launch-DK-Unifier.sh. Keep the entire native folder intact. On macOS/Linux use an extractor preserving Unix symlinks and permissions (unzip on those OSes). Do not run files from another OS folder. No runtime downloads or automatic updates. Experimental build.\n")
            for target,(root,data) in sorted(by_target.items()):
                family,arch = target.split("-",1)
                dest = prefix + FOLDERS[family] + "/" + arch + "/"
                for record in data["files"]:
                    rel = record["path"]
                    add_entry(z,root / rel,dest + rel)
                add_entry(z,root / MANIFEST,dest + MANIFEST)
        with zipfile.ZipFile(temporary) as z:
            bad = z.testzip()
            if bad is not None:
                raise ValueError("Archive CRC failure: "+bad)
        temporary.rename(archive)
    finally:
        if temporary.exists(): temporary.unlink()
    archive.with_name(archive.name+".sha256").write_text(digest(archive)+"  "+archive.name+"\n",encoding="utf-8")
    return archive

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stages", nargs="+", type=Path, help="Native stage directories, not arbitrary ZIP files")
    p.add_argument("--output", type=Path, default=Path("dist"))
    a=p.parse_args()
    print(assemble(a.stages,a.output))

if __name__ == "__main__":
    main()
