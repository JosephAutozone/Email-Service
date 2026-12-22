import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from finance_email_service import check_configuration, configure, send_email

class ApiTests(unittest.TestCase):
    def test_missing_profile(self):
        with tempfile.TemporaryDirectory() as d, patch.dict('os.environ', {'LOCALAPPDATA':d}):
            self.assertFalse(check_configuration('missing'))
    def test_invalid_id(self):
        with self.assertRaises(ValueError): check_configuration('../bad')
    def test_configure_requires_name(self):
        with self.assertRaises(ValueError): configure('demo','')
    def test_dry_run_no_outlook(self):
        from finance_email_service import api
        cfg={'sender':'sender@example.com','to':['to@example.com'],'cc':[],'bcc':[]}
        with tempfile.TemporaryDirectory() as d:
            with patch.object(api,'profile_dir',return_value=Path(d)), patch.object(api,'load_profile',return_value=(cfg,'Hello','Body')), patch.object(api,'send_outlook') as send:
                result=send_email('demo')
                self.assertEqual(result.status,'DRY_RUN')
                send.assert_not_called()

if __name__=='__main__': unittest.main()
