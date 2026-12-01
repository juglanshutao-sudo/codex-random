import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'examples/hand'
CLI = [sys.executable, str(ROOT/'audit.py')]


class DeliveryIO(unittest.TestCase):
    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as t:
            doc = Path(t, 'duplicate.json')
            doc.write_text('{"annotations":[],' + (SAMPLE/'clean.json').read_text().lstrip()[1:])
            r = subprocess.run(CLI+[doc,SAMPLE/'masks'],capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn(b'duplicate', r.stderr)
            self.assertEqual(r.stdout, b'')

    def test_inventory_lists_alias_by_its_own_name(self):
        with tempfile.TemporaryDirectory() as t:
            masks = Path(t, 'masks')
            shutil.copytree(SAMPLE/'masks', masks)
            (masks/'extra.png').symlink_to('10.png')
            r = subprocess.run(CLI+[SAMPLE/'clean.json',masks,'--inventory'],capture_output=True,text=True)
            self.assertEqual(r.returncode, 1)
            self.assertTrue(any(row['file_name']=='extra.png' and row['issues']=='unreferenced_png'
                                for row in csv.DictReader(io.StringIO(r.stdout))))

    def test_image_summary_keeps_scope_and_points_back_to_pixel(self):
        result = subprocess.run(CLI+[SAMPLE/'broken.json', SAMPLE/'masks', '--image-summary'],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(int(r["issue_rows"]) for r in rows), 4)
        self.assertEqual(sum(int(r["pixels"]) for r in rows), 14)
        self.assertTrue(any(json.loads(r["first_pixel_issue"]) == {"segment_id":0,"x":0,"y":0} for r in rows if r["first_pixel_issue"]))

    @unittest.skipUnless(Path('/dev/full').exists(), 'requires a failing output device')
    def test_output_failure(self):
        with open('/dev/full', 'wb', buffering=0) as full:
            r = subprocess.run(CLI+[SAMPLE/'clean.json',SAMPLE/'masks'],stdout=full,stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b'rows_with_issues=',r.stderr)
