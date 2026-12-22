import json
import tempfile
import unittest
from pathlib import Path
from project_setup import read_manifest, profile_ready

class ManifestTests(unittest.TestCase):
    def test_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'project.json'
            p.write_text(json.dumps({'schema_version':1,'project_id':'vcb_report','project_name':'VCB List Report','email':{'enabled':True,'profile':'vcb_report'}}))
            obj, profile = read_manifest(p)
            self.assertEqual(profile, 'vcb_report')
    def test_cross_profile_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'project.json'
            p.write_text(json.dumps({'schema_version':1,'project_id':'vcb_report','project_name':'VCB List Report','email':{'enabled':True,'profile':'other'}}))
            with self.assertRaises(ValueError): read_manifest(p)
    def test_missing_profile(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(profile_ready(Path(d), lambda _: (_ for _ in ()).throw(FileNotFoundError())))

if __name__ == '__main__': unittest.main()
