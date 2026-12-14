import unittest
from presence_monitor import PresenceState,presence_signature

class PresenceTests(unittest.TestCase):
    def row(self,node):
        return {"vendor_id":1133,"product_id":0xc52b,"node":node}
    def test_order_and_duplicates(self):
        a,b=self.row("a"),self.row("b")
        self.assertEqual(presence_signature([a,b,a]),presence_signature([b,a]))
    def test_same_count_replacement(self):
        state=PresenceState(presence_signature([self.row("a")]))
        self.assertTrue(state.update(presence_signature([self.row("b")])))
        self.assertTrue(state.update(presence_signature([self.row("a")])))
    def test_unchanged_and_empty(self):
        s=PresenceState(presence_signature([]))
        self.assertFalse(s.update(presence_signature([])))
    def test_failure_requires_refresh(self):
        s=PresenceState(presence_signature([]))
        s.failed()
        self.assertTrue(s.update(presence_signature([])))
    def test_missing_baseline(self):
        self.assertTrue(PresenceState().update(presence_signature([])))
    def test_invalid_payload(self):
        for invalid in ({},[{}],[{"vendor_id":True,"product_id":0xc52b,"node":"x"}]):
            with self.assertRaises(ValueError):
                presence_signature(invalid)
