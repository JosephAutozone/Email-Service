import sys
import unittest
from unittest.mock import patch
from finance_email_service import email_service as cli

class CliRegistryTests(unittest.TestCase):
    def test_configure_passes_registry(self):
        argv = ['email_service.py','--profile','prueba_variables','--configure','--variables-registry','variables.example.json']
        with patch.object(sys,'argv',argv), patch.object(cli,'setup_gui',return_value=True) as gui:
            self.assertEqual(cli.main(),0)
            self.assertIn('report_date',gui.call_args.kwargs['registry'])
    def test_missing_registry_fails_closed(self):
        argv=['email_service.py','--profile','prueba_variables','--configure','--variables-registry','missing_registry_123.json']
        with patch.object(sys,'argv',argv), patch.object(cli,'setup_gui') as gui:
            with self.assertRaises(FileNotFoundError): cli.main()
            gui.assert_not_called()
