import unittest
from demo import lookup

class ManualExamples(unittest.TestCase):
    def test_parameter(self):
        self.assertIn('Fd-07', lookup('MD630 fd07'))

    def test_symbols(self):
        self.assertIn('Err12', lookup('V1000 err，。1，2'))

    def test_no_prefix_or_wrong_model(self):
        self.assertNotIn('输入缺相', lookup('V1000 Err120'))
        self.assertNotIn('输入缺相', lookup('MD630 Err12'))

    def test_missing_detail(self):
        self.assertIn('请确认', lookup('V1000 缺相'))
