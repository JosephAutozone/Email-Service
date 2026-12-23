import tempfile
import unittest
from pathlib import Path
from finance_email_service.dedup import claim, finish

class DedupTests(unittest.TestCase):
    def test_claim_and_block(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            self.assertIsNone(claim(folder,'vcb.FY27.P04','one'))
            self.assertEqual(claim(folder,'vcb.FY27.P04','two'),('one','CLAIMED'))
            finish(folder,'vcb.FY27.P04','NOT_VERIFIED')
            self.assertEqual(claim(folder,'vcb.FY27.P04','three'),('one','NOT_VERIFIED'))
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): claim(Path(d),'../bad key','x')
