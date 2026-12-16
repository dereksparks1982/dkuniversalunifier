import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from firmware_workbench import *

class WorkbenchTests(unittest.TestCase):
    def test_hex_roundtrip_crosses_bank(self):
        image=Image(0xfff8,bytes(range(32)))
        self.assertEqual(parse_ihex(encode_ihex(image)),image)
    def test_bad_checksum(self):
        with self.assertRaises(ValueError):parse_ihex(b":010000000100\n:00000001FF\n")
    def test_missing_eof(self):
        with self.assertRaises(ValueError):parse_ihex(hex_record(0,0,b"a").encode())
    def test_sparse_rejected(self):
        s=hex_record(0,0,b"a")+hex_record(0,2,b"b")+hex_record(1,0,b"")
        with self.assertRaisesRegex(ValueError,"Sparse"):parse_ihex(s.encode())
    def test_overlap_rejected(self):
        s=hex_record(0,0,b"a")*2+hex_record(1,0,b"")
        with self.assertRaisesRegex(ValueError,"Overlapping"):parse_ihex(s.encode())
    def test_start_record_rejected(self):
        s=hex_record(0,0,b"a")+hex_record(5,0,b"\0"*4)+hex_record(1,0,b"")
        with self.assertRaises(ValueError):parse_ihex(s.encode())
    def test_edit_preserves_original(self):
        image=Image(0x100,b"abcd")
        self.assertEqual(image.patch(0x101,b"Z").data,b"aZcd")
        self.assertEqual(image.data,b"abcd")
        with self.assertRaises(ValueError):image.patch(0x104,b"X")
    def test_backup_and_export_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.bin";write_new(p,b"abc")
            image,original=load_image(p,16)
            self.assertEqual((image.base,original),(16,b"abc"))
            with self.assertRaises(FileExistsError):write_new(p,b"bad")
            self.assertEqual(p.read_bytes(),b"abc")
    def test_simulated_restore(self):
        original=Image(0,b"abc");sim=SimulatedProgrammer(original)
        edited=original.patch(1,b"Z")
        self.assertEqual(sim.program(edited),edited.sha256)
        self.assertEqual(sim.read(),edited)
        self.assertEqual(sim.restore(),original.sha256)
        self.assertEqual(sim.read(),original)
    def test_wrong_memory_map(self):
        sim=SimulatedProgrammer(Image(0,b"abc"))
        with self.assertRaises(ValueError):sim.program(Image(1,b"abc"))
        with self.assertRaises(ValueError):sim.program(Image(0,b"ab"))
    def test_compiler_mock(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sdcc";p.touch()
            def fake(args,**kw):
                self.assertEqual(args[1:],["-mmcs51","--out-fmt-ihx","main.c"])
                self.assertNotIn("shell",kw)
                (kw["cwd"]/"main.ihx").write_bytes(b":00000001FF\n")
                return SimpleNamespace(returncode=0,stdout="ok",stderr="")
            with patch("firmware_workbench.subprocess.run",side_effect=fake):
                data,log=compile_8051("void main(void) {}",p)
                self.assertIn(b":00000001FF",data)
                self.assertIn("ok",log)
    def test_compiler_failure(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"sdcc";p.touch()
            with patch("firmware_workbench.subprocess.run",return_value=SimpleNamespace(returncode=1,stdout="",stderr="syntax")):
                with self.assertRaisesRegex(RuntimeError,"syntax"):compile_8051("bad",p)
