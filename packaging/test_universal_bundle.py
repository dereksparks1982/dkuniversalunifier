import tempfile
import unittest
from pathlib import Path
import zipfile
from universal_bundle import REQUIRED, assemble, engine, launcher, write_manifest, validate_stage

class UniversalTests(unittest.TestCase):
    def make_stage(self,root,target,version="0.2.4",commit="a"*40):
        stage=root/target
        stage.mkdir()
        for name in (engine(target), launcher(target)):
            p=stage/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(b"test fixture, not executable")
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
