import json
from pathlib import Path
import tempfile
import unittest

from test_cli import HERE, SOURCE, run


class ReviewTools(unittest.TestCase):
    def test_crossing_distinguishes_both_ends_of_a_tie(self):
        r=run(SOURCE,'--explain')
        self.assertEqual(r.returncode,0,r.stderr)
        t=json.loads(r.stdout)['turns'][0]
        for side,measure,visit in [('before','2',2),('after','3',3)]:
            anchor=t['limits'][side][0]
            self.assertEqual((anchor['measure'],anchor['visit'],anchor['voice'],anchor['pitch']),
                             (measure,visit,'2','G4'))

    def test_comparison_aligns_by_performed_occurrence(self):
        proc=run(SOURCE,'--compare',str(HERE/'examples/final.musicxml'))
        self.assertEqual(proc.returncode,0,proc.stderr)
        comparison=json.loads(proc.stdout)['comparison']
        self.assertEqual((comparison['flags_before'],comparison['flags_after']),(3,0))
        by_visit={row['visit']:row for row in comparison['changes']}
        self.assertEqual(by_visit[8]['before']['direction'],'backward')
        self.assertIsNone(by_visit[8]['after'])
        self.assertIsNone(by_visit[13]['before'])
        self.assertEqual(by_visit[13]['after']['result'],'window')

    def test_different_music_cannot_be_called_a_pagination_fix(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'different.xml'
            p.write_text(SOURCE.read_text().replace('<step>G</step>','<step>A</step>'))
            r=run(SOURCE,'--compare',str(p))
            self.assertEqual(r.returncode,2)
            self.assertIn('different',r.stderr)

    def test_absent_layout_cannot_be_called_an_improvement(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'linear.xml'
            p.write_text(SOURCE.read_text().replace('new-page="yes"','new-system="yes"'))
            r=run(SOURCE,'--compare',str(p))
            self.assertEqual(r.returncode,2)
            self.assertIn('pagination',r.stderr)
