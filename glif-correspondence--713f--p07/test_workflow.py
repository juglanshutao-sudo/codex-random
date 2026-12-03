import argparse
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import glifmatch as gm
from test_alignment import glyph

BASE = Path(__file__).resolve().parent
SAMPLES = BASE/'samples'


class WorkflowTests(unittest.TestCase):
    def test_mismatched_upm_prevents_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/'samples'
            shutil.copytree(SAMPLES, source)
            info = source/'Regular.ufo/fontinfo.plist'
            data = plistlib.loads(info.read_bytes())
            data['unitsPerEm'] = 1000
            info.write_bytes(plistlib.dumps(data))
            args = argparse.Namespace(designspace=source/'Study.designspace',glifs=[],glyph='B',sources=None)
            with self.assertRaisesRegex(ValueError,'1000.*2048'):
                gm.load_pair(args)

    def test_bad_patch_diagnostic_on_valid_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'result'
            p = Path(tmp)/'bad.json'
            p.write_text('[]')
            cmd = [sys.executable, str(BASE/'glifmatch.py'),'apply','--designspace',
                   str(SAMPLES/'Study.designspace'),'--glyph','B','--patch',str(p),'-o',str(target)]
            result = subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn('JSON 对象',result.stderr)
            self.assertNotIn('Traceback',result.stderr)
            self.assertFalse(target.exists())

    def test_symmetric_nonoverlapping_contours_have_two_valid_routes(self):
        def square(x,y):
            return [(x+a,y+b,'line') for a,b in ((-10,-10),(10,-10),(10,10),(-10,10))]
        a = glyph([square(-50,0),square(50,0)])
        b = glyph([square(0,-50),square(0,50)])
        report = gm.analyze(a,b)
        self.assertEqual(report['status'],'ambiguous')
        self.assertEqual([[c['target'] for c in row['choices']] for row in report['rows']],[[0,1],[0,1]])
        for options in (['0:0:0','1:1:0'],['0:1:0','1:0:0']):
            self.assertEqual(len(gm.resolve(report,options)),2)

    def test_review_includes_both_symmetric_midpoints_and_hardens_glyph_label(self):
        import proofsheet
        a = (SAMPLES/'ambiguity-a.glif').read_bytes()
        b = (SAMPLES/'ambiguity-b.glif').read_bytes()
        report = gm.analyze(a,b)
        data = proofsheet.proof_data(a,b,report)
        routes = data['rows'][0]['choices']
        self.assertEqual(len(routes),2)
        self.assertNotEqual(routes[0]['frames'][5],routes[1]['frames'][5])
        self.assertEqual(routes[0]['frames'][0]['d'],data['left'][0]['d'])
        malicious = a.replace(b'name="cross"',b'name="&lt;/script&gt;"')
        html = proofsheet.review_html(malicious,b.replace(b'name="cross"',b'name="&lt;/script&gt;"'),
                                      {**report,'glyph':'</script>'})
        self.assertNotIn('"glyph": "</script>"',html)
