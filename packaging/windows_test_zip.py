"""Package a verified native Windows stage for invited hardware testers."""
import argparse
from pathlib import Path
import zipfile
from universal_bundle import validate_stage, digest

def package(root,output):
    data=validate_stage(root)
    if data["target"]!="windows-x86_64": raise ValueError("Expected Windows x64 stage")
    output.mkdir(parents=True,exist_ok=True)
    archive=output/("DK-Universal-Unifier-"+data["version"]+"-Windows-x64-TEST.zip")
    if archive.exists(): raise FileExistsError(archive)
    with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,allowZip64=True) as z:
        for path in sorted(root.rglob("*")):
            if path.is_symlink(): raise ValueError("Unexpected Windows stage symlink")
            if path.is_file(): z.write(path,path.relative_to(root).as_posix())
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None: raise ValueError("Corrupt Windows test archive")
    archive.with_suffix(".zip.sha256").write_text(digest(archive)+"  "+archive.name+"\n",encoding="utf-8")
    return archive

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",type=Path)
    p.add_argument("--output",type=Path,default=Path("dist/test"))
    a=p.parse_args()
    print(package(a.stage,a.output))
