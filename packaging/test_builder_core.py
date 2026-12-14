import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/"builder"))
import builder_core as core

class BuilderTests(unittest.TestCase):
    def make_payload(self,root):
        (root/"source/.cargo").mkdir(parents=True)
        (root/"source/vendor-crates").mkdir()
        (root/"source/packaging").mkdir()
        (root/"toolchain/bin").mkdir(parents=True)
        (root/"source/VERSION").write_text("0.4.0")
        for path in ("Cargo.lock",".cargo/config.toml","packaging/build_portable.py"):
            (root/"source"/path).touch()
        for name in core.REQUIRED_TOOLS:
            p=root/"toolchain/bin"/name;p.touch();p.chmod(0o755)
        (root/"BUILDER-MANIFEST.json").write_text(json.dumps({"schema":1,"target":"linux-x86_64","version":"0.4.0","commit":"a"*40}))
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux payload test")
    def test_missing_component(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.make_payload(root)
            with patch.object(core,"native_target",return_value="linux-x86_64"):
                self.assertEqual(core.metadata(root)["version"],"0.4.0")
                (root/"toolchain/bin/rustc").unlink()
                with self.assertRaisesRegex(RuntimeError,"rustc"):core.metadata(root)
    def test_environment_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            work=Path(d)
            env=core.build_environment(work/"tools",work)
            self.assertEqual(env["PATH"],str(work/"tools/bin"))
            self.assertEqual(env["CARGO_NET_OFFLINE"],"true")
            self.assertEqual(env["HOME"],str(work/"home"))
            self.assertNotIn("PYTHONPATH",env)
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux payload test")
    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);self.make_payload(root)
            output=root/"existing";output.mkdir()
            (output/"keep").write_text("keep")
            with patch.object(core,"native_target",return_value="linux-x86_64"):
                with self.assertRaises(FileExistsError):core.build(root,output)
            self.assertEqual((output/"keep").read_text(),"keep")
