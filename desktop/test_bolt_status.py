import unittest
from receiver_model import merge_inventory,receiver_choices,slot_summary,device_details

class BoltStatusTests(unittest.TestCase):
    def status(self,complete=True):
        return {"uid":"BOLT-1","product_id":0xc548,"capacity":6,"paired_count":1,"free_slots":5,
                "stored_slots_complete":complete,"stored_slots":[{"slot":1,"kind":"mouse","codename":"Test mouse","encrypted":True}]}
    def test_stored_only(self):
        groups=merge_inventory([], [self.status()])
        self.assertEqual(groups[0]["receiver"]["name"],"Logi Bolt Receiver")
        self.assertTrue(groups[0]["paired"][0]["stored_only"])
        self.assertFalse(groups[0]["paired"][0]["online"])
        self.assertIn("encryption: Yes",device_details(groups[0]["paired"][0]))
    def test_partial_not_invented(self):
        self.assertEqual(merge_inventory([], [self.status(False)])[0]["paired"],[])
    def test_full_receiver(self):
        r={"uid":"BOLT-1","product_id":0xc548,"protocol":"logitech_bolt"}
        s=dict(self.status(),paired_count=6,free_slots=0,stored_slots_complete=False)
        self.assertTrue(receiver_choices([r],[],[s],allow_bolt=True)[0]["full"])
        self.assertEqual(receiver_choices([r],[],[s]),[])
    def test_capacity(self):
        self.assertIn("6 max",slot_summary(0xc548,[{"slot":1}]))
