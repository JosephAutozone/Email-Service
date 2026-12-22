import tempfile
import unittest
from pathlib import Path
from finance_email_service import rich_text

class RichTests(unittest.TestCase):
    def test_bold_variable(self):
        runs=[{'text':'Report {report_date}','styles':['bold']}]
        html=rich_text.render(runs,{'report_date':'12/18/2026'},{'report_date':{}})
        self.assertIn('<strong>Report 12/18/2026</strong>',html)
    def test_escape(self):
        html=rich_text.render([{'text':'{x}','styles':[]}],{'x':'<script>alert(1)</script>'})
        self.assertNotIn('<script>',html)
        self.assertIn('&lt;script&gt;',html)
    def test_missing(self):
        with self.assertRaises(ValueError): rich_text.render([{'text':'{x}','styles':[]}],{})
    def test_roundtrip(self):
        runs=[{'text':'Hello ','styles':[]},{'text':'world','styles':['italic','underline']}]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'body_rich.json'
            p.write_text(rich_text.serialize(runs),encoding='utf-8')
            self.assertEqual(rich_text.load(p),runs)
            self.assertEqual(rich_text.plain(runs),'Hello world')
    def test_invalid_format(self):
        with self.assertRaises(ValueError): rich_text.render([{'text':'x','styles':['script']}],{})
