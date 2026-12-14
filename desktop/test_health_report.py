import unittest
from health_report import build_health_report

class ReportTests(unittest.TestCase):
    def test_excludes_private_identity_and_arbitrary_names(self):
        inventory = [{"receiver":{"vendor_id":1133,"product_id":0xc52b,"unique_id":"SECRET1","name":"SECRET2"},"paired":[{"slot":1,"kind":"keyboard","online":True,"wpid":16461,"codename":"SECRET3","model_info":{"serial_number":"SECRET4","unit_id":[12,34,56,78]},"battery":{"level":"SECRET5"}}]}]
        report = build_health_report(inventory,"0.2.6","Linux","x86_64")
        self.assertNotIn("SECRET",report)
        self.assertIn("404D",report)
        self.assertIn("keyboard",report)
    def test_empty_inventory(self):
        self.assertIn("No devices were reported",build_health_report([],"0.2.6","Windows","x86_64"))
    def test_offline_not_fault(self):
        report=build_health_report([{"receiver":{"vendor_id":1133,"product_id":0xc52b},"paired":[{"slot":1,"online":False}]}],"0.2.6","Linux","x86_64")
        self.assertIn("offline / unreachable",report)
        self.assertIn("not necessarily faulty",report)
