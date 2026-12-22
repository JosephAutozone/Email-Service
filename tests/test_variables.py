import unittest
from finance_email_service.variables import load_registry, validate_templates

class VariableTests(unittest.TestCase):
    def setUp(self):
        self.registry = load_registry({'schema_version':1,'variables':[{'name':'report_date','description':'Fecha','example':'2026-12-21'}]})
    def test_valid(self):
        self.assertEqual(validate_templates('Date {report_date}', 'Hello', self.registry, {'report_date':'today'}), {'report_date'})
    def test_unknown(self):
        with self.assertRaises(ValueError): validate_templates('Date {unknown}', 'Hello', self.registry)
    def test_missing_value(self):
        with self.assertRaises(ValueError): validate_templates('Date {report_date}', 'Hello', self.registry, {})
    def test_duplicate_registry(self):
        with self.assertRaises(ValueError): load_registry({'schema_version':1,'variables':[{'name':'x','description':'a','example':'a'},{'name':'x','description':'b','example':'b'}]})
    def test_no_registry_legacy(self):
        self.assertEqual(validate_templates('Hi {x}', 'Body', None), {'x'})
