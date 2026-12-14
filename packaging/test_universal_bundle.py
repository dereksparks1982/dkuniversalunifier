import tempfile
import struct
import unittest
from pathlib import Path
import zipfile
from universal_bundle import REQUIRED, assemble, engine, launcher, write_manifest, validate_stage

def header_fixture(target):
    family,arch=target.split("-",1)
    b=bytearray(128)
    if family=="windows":
        b[:2]=b"MZ";struct.pack_into("<I",b,60,64)
        b[64:68]=b"PE\0\0"
        struct.pack_into("<H",b,68,0x8664 if arch=="x86_64" else 0xaa64)
        struct.pack_into("<H",b,88,0x20b)
    elif family=="linux":
        b[:6]=b"\x7fELF\x02\x01"
        struct.pack_into("<HH",b,16,3,62 if arch=="x86_64" else 183)
    else:
        b[:4]=b"\xcf\xfa\xed\xfe"
        struct.pack_into("<I",b,4,0x01000007 if arch=="x86_64" else 0x0100000c)
        struct.pack_into("<I",b,12,2)
    return bytes(b)

class UniversalTests(unittest.TestCase):
    def make_stage(self,root,target,version="0.2.4",commit="a"*40):
        stage=root/target
        stage.mkdir()
        for name in (engine(target), launcher(target)):
            p=stage/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(header_fixture(target))  # synthetic headers only, never distribute
            p.chmod(0o755)
        write_manifest(stage,target,version,commit)
        return stage

    def test_missing_platform_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            s=self.make_stage(p,"linux-x86_64")
            with self.assertRaisesRegex(ValueError,"incomplete"):
                assemble([s],p/"out")

    def test_mixed_commit_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            stages=[self.make_stage(p,t,commit=("b" if t=="linux-x86_64" else "a")*40) for t in REQUIRED]
            with self.assertRaisesRegex(ValueError,"same version and Git commit"):
                assemble(stages,p/"out")

    def test_modified_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"linux-x86_64")
            (s/engine("linux-x86_64")).write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError,"changed"):
                validate_stage(s)

    def test_placeholder_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"windows-x86_64")
            (s/launcher("windows-x86_64")).write_bytes(b"not an executable")
            with self.assertRaises(ValueError):
                write_manifest(s,"windows-x86_64","0.3.2","a"*40)

    def test_wrong_architecture_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"macos-arm64")
            (s/engine("macos-arm64")).write_bytes(header_fixture("macos-x86_64"))
            with self.assertRaisesRegex(ValueError,"Mach-O"):
                write_manifest(s,"macos-arm64","0.3.2","a"*40)

    def test_complete_matrix(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            stages=[self.make_stage(p,t) for t in REQUIRED]
            result=assemble(stages,p/"out")
            with zipfile.ZipFile(result) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("DK Universal Unifier/Windows/x86_64/DKUniversalUnifier.exe",z.namelist())
                self.assertIn("DK Universal Unifier/macOS/arm64/DKUniversalUnifier.app/Contents/MacOS/DKUniversalUnifier",z.namelist())
                self.assertIn("DK Universal Unifier/Linux/x86_64/DKUniversalUnifier",z.namelist())

if __name__ == "__main__":
    unittest.main()
