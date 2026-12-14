import unittest
from firmware_model import assess, report
class FirmwareTests(unittest.TestCase):
    def receiver(self,boot,pid=0xc52b):
        return {"vendor_id":0x046d,"product_id":pid,"unique_id":"PRIVATE-UID","dk_status":{"firmware":{"version":"12.08","bootloader":boot}}}
    def test_nordic(self):
        self.assertIn("unsigned",assess(self.receiver("01.02"))["signature"])
        self.assertIn("Signed",assess(self.receiver("01.04"))["signature"])
    def test_texas(self):
        self.assertIn("unsigned",assess(self.receiver("03.01"))["signature"])
        self.assertIn("Signed",assess(self.receiver("03.02"))["signature"])
    def test_unknown(self):
        for v in (None,"garbage","00.00","05.01","1.02"):
            self.assertEqual(assess(self.receiver(v))["signature"],"Unknown")
    def test_bolt_and_other_vendor(self):
        self.assertIn("Signed",assess(self.receiver(None,0xc548))["signature"])
        self.assertEqual(assess({"vendor_id":1,"product_id":0xc52b})["signature"],"Unknown")
    def test_never_authorizes_and_private_report(self):
        r=self.receiver("01.02")
        self.assertIn("Disabled",assess(r)["programming"])
        s=report([{"receiver":r,"paired":[{"stored_serial":"SECRET"}]}],True)
        self.assertNotIn("PRIVATE-UID",s)
        self.assertNotIn("SECRET",s)
        self.assertIn("outdated",s)
