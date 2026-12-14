import unittest
import tempfile
from pathlib import Path
from fwupd_adapter import parse_export, read_export, render, MAX_BYTES

class ImportTests(unittest.TestCase):
    def device(self,**updates):
        d={"Plugin":"logitech_hidpp","Protocols":["com.logitech.unifying"],
           "InstanceIds":[r"HIDRAW\VEN_046D&DEV_C52B"],"Version":"RQR12.08.B0030",
           "VersionBootloader":"BOT01.04.B0000","Flags":["signed-payload"],
           "Serial":"PRIVATE","Name":"PRIVATE","DeviceId":"PRIVATE"}
        d.update(updates)
        return d
    def test_supported_and_privacy(self):
        rows=parse_export({"Devices":[self.device()]})
        self.assertEqual(rows[0]["pid"],"C52B")
        self.assertIn("Signed",rows[0]["signature"])
        self.assertNotIn("PRIVATE",render(rows))
    def test_other_plugin(self):
        self.assertEqual(parse_export({"Devices":[self.device(Plugin="other")]}),[])
    def test_conflicting_family(self):
        self.assertEqual(parse_export({"Devices":[self.device(InstanceIds=[r"HIDRAW\VEN_046D&DEV_C548"])]}),[])
    def test_conflicting_flags(self):
        self.assertIn("Conflicting",parse_export({"Devices":[self.device(Flags=["signed-payload","unsigned-payload"])]})[0]["signature"])
    def test_invalid_shape(self):
        with self.assertRaises(ValueError): parse_export({"Devices":{}})
    def test_unknown_id_not_invented(self):
        self.assertEqual(parse_export({"Devices":[self.device(InstanceIds=[])]})[0]["pid"],"Unavailable")
    def test_arbitrary_version_not_echoed(self):
        self.assertEqual(parse_export({"Devices":[self.device(Version="PRIVATE") ]})[0]["firmware"],"Unavailable")
    def test_file_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"large.json"
            p.write_bytes(b" "* (MAX_BYTES+1))
            with self.assertRaises(ValueError): read_export(p)
