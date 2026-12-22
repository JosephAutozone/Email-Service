import tempfile
import unittest
from pathlib import Path
from finance_email_service.email_validation import validate_recipients, validate_attachments

class Tests(unittest.TestCase):
    def test_valid(self):
        validate_recipients('sender@example.com', ['a@example.com'], [], [])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            validate_recipients('sender@example.com', ['a@example.com'], ['A@example.com'], [])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            validate_recipients('sender@example.com', ['bad address'], [], [])
    def test_files(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'test.csv'
            f.write_text('a,b\n1,2')
            self.assertEqual(validate_attachments([f]), [f.resolve()])
            with self.assertRaises(ValueError):
                validate_attachments([f, f])
            f.write_text('')
            with self.assertRaises(ValueError):
                validate_attachments([f])
    def test_disallowed(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'test.exe'
            f.write_bytes(b'123')
            with self.assertRaises(ValueError):
                validate_attachments([f])

if __name__ == '__main__':
    unittest.main()
