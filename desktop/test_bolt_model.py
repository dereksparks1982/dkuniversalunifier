import unittest
from bolt_model import passkey_instructions,selection_command
from receiver_model import receiver_choices
class BoltTests(unittest.TestCase):
    def test_keyboard(self):
        self.assertIn("012345",passkey_instructions({"method":"keyboard","digits":"012345"}))
        with self.assertRaises(ValueError): passkey_instructions({"method":"keyboard","digits":"123"})
    def test_pointer(self):
        self.assertIn("both buttons",passkey_instructions({"method":"pointer","clicks":["Left","Right"]*5}))
        with self.assertRaises(ValueError): passkey_instructions({"method":"pointer","clicks":["Left"]})
    def test_explicit_selection(self):
        self.assertEqual(selection_command([2,4],1),"select 4\n")
        for i in (-1,2,True):
            with self.assertRaises(ValueError): selection_command([2,4],i)
    def test_opt_in(self):
        r={"protocol":"logitech_bolt","product_id":0xc548,"uid":"A"}
        self.assertEqual(receiver_choices([r],[]),[])
        self.assertIn("experimental",receiver_choices([r],[],allow_bolt=True)[0]["label"])
    def test_unknown_bolt_model_not_enabled(self):
        r={"protocol":"logitech_bolt","product_id":0xc549,"uid":"A"}
        self.assertEqual(receiver_choices([r],[],allow_bolt=True),[])
