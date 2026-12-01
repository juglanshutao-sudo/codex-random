"""Regression cases from an independent cello-part review."""
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from test_cli import run

PITCH = '<pitch><step>C</step><octave>4</octave></pitch>'

def input_bytes(early='', late='', added=''):
    return f"""<score-partwise><part id="P1">
    <measure number="17"><attributes><divisions>2</divisions></attributes><sound tempo="60"/>
    <note {late}>{PITCH}<duration>6</duration>{added}</note>
    <note><rest/><duration>2</duration></note></measure>
    <measure number="18"><print new-page="yes"/><note><rest/><duration>4</duration></note>
    <note {early}>{PITCH}<duration>4</duration></note></measure></part></score-partwise>""".encode()

class Offsets(unittest.TestCase):
    def run_input(self, early='', late='', added='', mxl=False, flags=()):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / ('score.mxl' if mxl else 'score.xml')
            score = input_bytes(early,late,added)
            if mxl:
                with ZipFile(file,'w') as z:
                    z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="s.xml"/></rootfiles></container>')
                    z.writestr('s.xml',score)
            else:
                file.write_bytes(score)
            return run(file,'--minimum','3',*flags)

    def test_signed_offsets_keep_written_boundary_at_four_seconds(self):
        for early,late,left,right,result in [
            ('','release="2"',0,2,'short'),
            ('attack="-2"','',1,1,'short'),
            ('attack=".5"','release="-1"',1.5,2.25,'window'),
            ('attack="-0"','release="+0"',1,2,'window')]:
            with self.subTest(early=early,late=late):
                proc=self.run_input(early,late)
                self.assertEqual(proc.returncode,0,proc.stderr)
                row=json.loads(proc.stdout)['turns'][0]
                self.assertEqual((row['boundary_seconds'],row['before_seconds'],row['after_seconds'],row['result']),
                                 (4,left,right,result))

    def test_compressed_and_filtered(self):
        r=self.run_input(late='release="2"',mxl=True,flags=('--windows-only',))
        self.assertEqual(json.loads(r.stdout)['turns'],[])

    def test_invalid_or_ambiguous_offsets_are_diagnosed(self):
        for early,late,added in [('attack="-5"','',''),('','release="3"',''),
                                 ('','release="-6"',''),('','attack="15"',''),
                                 ('','release="1"','<tie type="start"/>')]:
            proc=self.run_input(early,late,added)
            self.assertEqual(proc.returncode,2,(early,late,proc.stdout))
            self.assertIn('measure',proc.stderr)
