import unittest
from receiver_model import receiver_choices, pairing_message, battery_label, slot_summary, receiver_details, device_details

class ReceiverTests(unittest.TestCase):
    def test_two_receivers(self):
        a = dict(protocol="logitech_unifying", uid="A", product_id=0xc52b)
        b = dict(a, uid="B")
        inventory = [{"receiver":{"unique_id":"B","product_id":0xc52b},"paired":[{"slot":1,"codename":"Mouse"}]}]
        rows = receiver_choices([a,b],inventory)
        self.assertIn("Slots unknown",rows[0]["label"])
        self.assertIn("Mouse",rows[1]["label"])
        self.assertIn("1 reported / 6 max",rows[1]["label"])
    def test_missing_identity(self):
        self.assertEqual(receiver_choices([dict(protocol="logitech_unifying",uid=None,product_id=0xc52b)],[]),[])
    def test_timeout(self):
        self.assertIn("switch it on",pairing_message("receiver reported pairing error 0x01"))
    def test_permissions(self):
        self.assertIn("Do not run",pairing_message("Permission denied (os error 13)"))

    def test_battery_reports_level_when_percentage_missing(self):
        self.assertEqual(battery_label({"battery":{"percentage":None,"level":"full"}}), "Full")
        self.assertEqual(battery_label({"battery":{"percentage":0,"level":"critical"}}), "0%")
        self.assertEqual(battery_label({"battery":None}), "Unavailable")
        self.assertEqual(battery_label({"battery":{"level":"unknown"}}), "Unavailable")

    def test_slots_include_offline_and_deduplicate(self):
        devices = [{"slot":1,"online":True},{"slot":2,"online":False},{"slot":2}]
        self.assertEqual(slot_summary(0xc52b, devices), "2 reported / 6 max; up to 4 free")
        self.assertEqual(slot_summary(0xc532, [{"slot":s} for s in range(1,7)]), "6 reported / 6 max; full")
        self.assertEqual(slot_summary(0xc548,devices), "2 reported / 6 max; up to 4 free")
        self.assertIn("capacity unknown", slot_summary(0xc549,devices))
    def test_offline_identity_is_not_invented(self):
        detail = device_details({"slot":3,"online":False})
        self.assertIn("Offline / unreachable",detail)
        self.assertIn("Wireless product ID: Unavailable",detail)
        self.assertIn("Slot retained",detail)
    def test_receiver_firmware_unknown(self):
        self.assertIn("Firmware version: Not yet available",receiver_details({"vendor_id":1133,"product_id":0xc52b},[]))

    def test_duplicate_receiver_identity_rejected(self):
        a = dict(protocol="logitech_unifying", uid="AB", product_id=0xc52b)
        b = dict(a, uid="ab")
        self.assertEqual(receiver_choices([a,b],[]), [])
    def test_full_receiver_flag(self):
        r = dict(protocol="logitech_unifying", uid="A", product_id=0xc52b)
        inv = [{"receiver":{"unique_id":"A","product_id":0xc52b},"paired":[{"slot":s} for s in range(1,7)]}]
        self.assertTrue(receiver_choices([r],inv)[0]["full"])
        self.assertFalse(receiver_choices([r],None)[0]["full"])

if __name__ == "__main__": unittest.main()
