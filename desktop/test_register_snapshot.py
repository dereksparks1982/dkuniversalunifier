import unittest
from receiver_model import measured_summary, merge_inventory, receiver_choices

class RegisterSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.r={"uid":"A","product_id":0xc52b,"capacity":6,"paired_count":2,"free_slots":4,
                "stored_slots_complete":True,"stored_slots":[{"slot":1,"wpid":16461,"codename":"K400"},{"slot":2,"wpid":16465,"codename":"M510"}]}
        self.inventory=[{"receiver":{"vendor_id":1133,"product_id":0xc52b,"unique_id":"A"},"paired":[{"slot":1,"online":True,"codename":"K400"}]}]
    def test_complete_register_snapshot_supplements_slots(self):
        paired=merge_inventory(self.inventory,[self.r])[0]["paired"]
        self.assertEqual(len(paired),2)
        self.assertTrue(paired[0]["online"])
        self.assertTrue(paired[1]["stored_only"])
        self.assertFalse(paired[1]["online"])
    def test_incomplete_snapshot_not_merged(self):
        self.r["stored_slots_complete"]=False
        self.assertEqual(len(merge_inventory(self.inventory,[self.r])[0]["paired"]),1)
    def test_measured_count(self):
        self.assertEqual(measured_summary(self.r),"Receiver reports 2 / 6 paired; 4 free")
        self.r["free_slots"]=99
        self.assertIn("not confirmed",measured_summary(self.r))
    def test_receiver_choice_uses_count(self):
        rows=receiver_choices([{"protocol":"logitech_unifying","uid":"A","product_id":0xc52b}],self.inventory,[self.r])
        self.assertIn("4 free",rows[0]["label"])
    def test_duplicate_status_not_used(self):
        self.assertEqual(len(merge_inventory(self.inventory,[self.r,self.r])[0]["paired"]),1)
