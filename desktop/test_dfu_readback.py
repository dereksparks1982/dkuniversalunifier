import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dfu_readback import *
ROW='Found DFU: [1209:0001] ver=0100, devnum=7, cfg=1, intf=0, path="1-2.3", alt=0, name="Example", serial="ABCD1234"'
class ReadbackTests(unittest.TestCase):
    def test_parse(self):
        t=parse_list(ROW)[0]
        self.assertEqual(t.serial,"ABCD1234")
        self.assertIn(",1209:0001",t.selector())
        self.assertIn(",ABCD1234",t.selector())
        self.assertNotIn("--detach",t.selector())
    def test_runtime_ignored(self):
        self.assertEqual(parse_list(ROW.replace("Found DFU:","Found Runtime:")),[])
    def test_empty_serial(self):
        self.assertEqual(parse_list(ROW.replace("ABCD1234","")),[])
    def test_bad_listing(self):
        with self.assertRaises(ValueError):parse_list("Found DFU: nonsense")
    def backend(self,d):
        p=Path(d)/"dfu-util";p.touch()
        return DfuReadback(p)
    def test_duplicate_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            b=self.backend(d);t=parse_list(ROW)[0]
            with patch.object(b,"discover",return_value=[t,t]):
                with self.assertRaisesRegex(RuntimeError,"ambiguous"):b.read(t,3)
    def test_matching_reads(self):
        with tempfile.TemporaryDirectory() as d:
            b=self.backend(d);t=parse_list(ROW)[0]
            def run(args):
                self.assertEqual(args[-2],"--upload")
                self.assertNotIn("--download",args)
                self.assertIn("4",args)
                Path(args[-1]).write_bytes(b"abc")
                return ""
            with patch.object(b,"discover",return_value=[t]),patch.object(b,"_run",side_effect=run) as f:
                self.assertEqual(b.read(t,3),b"abc")
                self.assertEqual(f.call_count,2)
    def test_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            b=self.backend(d);t=parse_list(ROW)[0]
            def run(args):
                Path(args[-1]).write_bytes(b"abc" if args[-1].endswith("0.bin") else b"xyz")
                return ""
            with patch.object(b,"discover",return_value=[t]),patch.object(b,"_run",side_effect=run):
                with self.assertRaisesRegex(RuntimeError,"changed"):b.read(t,3)
    def test_wrong_length(self):
        with tempfile.TemporaryDirectory() as d:
            b=self.backend(d);t=parse_list(ROW)[0]
            def run(args):
                Path(args[-1]).write_bytes(b"abcd")
                return ""
            with patch.object(b,"discover",return_value=[t]),patch.object(b,"_run",side_effect=run):
                with self.assertRaisesRegex(RuntimeError,"length"):b.read(t,3)
    def test_backup_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"backup.dkfwbackup";t=parse_list(ROW)[0]
            save_backup(path,t,b"abc")
            self.assertEqual(load_backup(path),(t,b"abc"))
            with self.assertRaises(FileExistsError):save_backup(path,t,b"bad")
            obj=json.loads(path.read_text());obj["sha256"]="0"*64
            path.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):load_backup(path)
    def test_compare(self):
        original=Image(16,b"abcdef")
        edited=Image(16,b"aXYdZf")
        self.assertEqual(compare_images(original,edited),(3,[(17,18),(20,20)]))
        with self.assertRaises(ValueError):compare_images(original,Image(0,b"abcdef"))
