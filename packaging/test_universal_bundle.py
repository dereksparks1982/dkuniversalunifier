import tempfile
import os
from windows_test_zip import package as package_windows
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

    @unittest.skipIf(os.name == "nt", "Universal assembly fixtures require POSIX executable modes; run on Unix assembly host")
    def test_missing_platform_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            s=self.make_stage(p,"linux-x86_64")
            with self.assertRaisesRegex(ValueError,"incomplete"):
                assemble([s],p/"out")

    @unittest.skipIf(os.name == "nt", "Universal assembly fixtures require POSIX executable modes; run on Unix assembly host")
    def test_mixed_commit_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            stages=[self.make_stage(p,t,commit=("b" if t=="linux-x86_64" else "a")*40) for t in REQUIRED]
            with self.assertRaisesRegex(ValueError,"same version and Git commit"):
                assemble(stages,p/"out")

    @unittest.skipIf(os.name == "nt", "Universal assembly fixtures require POSIX executable modes; run on Unix assembly host")
    def test_modified_file_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"linux-x86_64")
            (s/engine("linux-x86_64")).write_bytes(b"modified")
            with self.assertRaisesRegex(ValueError,"changed"):
                validate_stage(s)

    def test_native_windows_stage_and_test_archive(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            stage=self.make_stage(root,"windows-x86_64",version="0.3.5")
            self.assertEqual(validate_stage(stage)["target"],"windows-x86_64")
            archive=package_windows(stage,root/"out")
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertIn("DKUniversalUnifier.exe",z.namelist())
                self.assertIn("dkunifier.exe",z.namelist())
            self.assertTrue(archive.with_suffix(".zip.sha256").is_file())

    @unittest.skipIf(os.name == "nt", "POSIX permission simulation")
    def test_windows_stage_portable_modes(self):
        with tempfile.TemporaryDirectory() as d:
            stage=self.make_stage(Path(d),"windows-x86_64")
            (stage/engine("windows-x86_64")).chmod(0o644)
            self.assertEqual(validate_stage(stage)["target"],"windows-x86_64")

    def test_windows_stage_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            stage=self.make_stage(Path(d),"windows-x86_64")
            (stage/engine("windows-x86_64")).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"changed"):
                validate_stage(stage)

    def test_placeholder_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"windows-x86_64")
            (s/launcher("windows-x86_64")).write_bytes(b"not an executable")
            with self.assertRaises(ValueError):
                write_manifest(s,"windows-x86_64","0.3.2","a"*40)

    @unittest.skipIf(os.name == "nt", "Universal assembly fixtures require POSIX executable modes; run on Unix assembly host")
    def test_wrong_architecture_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            s=self.make_stage(Path(d),"macos-arm64")
            (s/engine("macos-arm64")).write_bytes(header_fixture("macos-x86_64"))
            with self.assertRaisesRegex(ValueError,"Mach-O"):
                write_manifest(s,"macos-arm64","0.3.2","a"*40)

    @unittest.skipIf(os.name == "nt", "Universal assembly fixtures require POSIX executable modes; run on Unix assembly host")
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
