import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from finance_email_service import api

class IntegrationTests(unittest.TestCase):
    def test_real_send_claim_and_duplicate(self):
        cfg={'sender':'sender@example.com','to':['to@example.com'],'cc':[],'bcc':[]}
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            with patch.object(api,'profile_dir',return_value=folder), patch.object(api,'load_profile',return_value=(cfg,'Report','Body')), patch.object(api,'send_outlook',return_value='NOT_VERIFIED') as send:
                first=api.send_email('demo',dry_run=False,idempotency_key='demo.P4')
                second=api.send_email('demo',dry_run=False,idempotency_key='demo.P4')
                self.assertEqual(first.status,'NOT_VERIFIED')
                self.assertEqual(second.status,'DUPLICATE_BLOCKED')
                self.assertEqual(send.call_count,1)
                self.assertEqual(send.call_args.args[1],'Report')
                self.assertTrue(send.call_args.kwargs['operation_id'])
    def test_send_requires_key(self):
        cfg={'sender':'sender@example.com','to':['to@example.com'],'cc':[],'bcc':[]}
        with tempfile.TemporaryDirectory() as d:
            with patch.object(api,'profile_dir',return_value=Path(d)),patch.object(api,'load_profile',return_value=(cfg,'Subject','Body')):
                with self.assertRaises(ValueError): api.send_email('demo',dry_run=False)
