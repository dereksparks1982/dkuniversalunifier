import unittest
from receiver_model import receiver_choices, pairing_message, battery_label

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

if __name__ == "__main__": unittest.main()
