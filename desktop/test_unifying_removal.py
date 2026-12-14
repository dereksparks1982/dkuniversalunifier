import unittest
from receiver_model import removal_arguments,merge_inventory

class RemovalTests(unittest.TestCase):
    def setup_receiver(self,online=False):
        device={"slot":1,"wpid":0x404d,"codename":"K400","online":online,"stored_only":not online,"stored_serial":"11223344"}
        receiver={"vendor_id":1133,"product_id":0xc52b,"unique_id":"A",
                  "dk_status":{"stored_slots_complete":True,"stored_slots":[dict(device)]}}
        return receiver,device,[{"receiver":receiver,"paired":[device]}]
    def test_sleeping_device_removal(self):
        r,d,groups=self.setup_receiver()
        self.assertEqual(removal_arguments(r,d,groups),["unpair-stored","50475","A","1","16461","11223344","--experimental","--confirm"])
    def test_online_prefers_stored_identity(self):
        r,d,groups=self.setup_receiver(True)
        self.assertEqual(removal_arguments(r,d,groups)[0],"unpair-stored")
    def test_online_fallback(self):
        r,d,groups=self.setup_receiver(True)
        r.pop("dk_status")
        self.assertEqual(removal_arguments(r,d,groups)[0],"unpair")
    def test_offline_incomplete(self):
        r,d,groups=self.setup_receiver()
        r["dk_status"]["stored_slots_complete"]=False
        self.assertIsNone(removal_arguments(r,d,groups))
    def test_identity_mismatch(self):
        r,d,groups=self.setup_receiver(True)
        d["stored_serial"]="55667788"
        self.assertIsNone(removal_arguments(r,d,groups))
    def test_ambiguous_receiver(self):
        r,d,groups=self.setup_receiver()
        groups.append({"receiver":dict(r,unique_id="a"),"paired":[]})
        self.assertIsNone(removal_arguments(r,d,groups))
    def test_bolt_not_changed(self):
        r,d,groups=self.setup_receiver()
        r["product_id"]=0xc548
        self.assertIsNone(removal_arguments(r,d,groups))
    def test_case_conflict_not_duplicated(self):
        r,d,groups=self.setup_receiver()
        status=dict(r["dk_status"],uid="a",product_id=0xc52b)
        self.assertEqual(len(merge_inventory(groups,[status])),1)
