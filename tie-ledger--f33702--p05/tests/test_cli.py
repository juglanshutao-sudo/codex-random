import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

BASE = Path(__file__).resolve().parents[1]
GOOD = BASE / 'examples/33b-Spanners-Tie.xml'
DANGLING = BASE / 'examples/33i-Ties-NotEnded.xml'
REVIEW = BASE / 'examples/33k-Tie-Types.xml'


def run(*args):
    return subprocess.run([sys.executable, '-B', str(BASE / 'tie_ledger.py'), *map(str, args)],
                          text=True, capture_output=True)


class CommandLine(unittest.TestCase):
    def test_json_archive_and_xml_have_same_result(self):
        with TemporaryDirectory() as tmp:
            mxl = Path(tmp) / 'score.mxl'
            with ZipFile(mxl, 'w') as z:
                z.writestr('META-INF/container.xml', '<container><rootfiles><rootfile full-path="book/score.xml"/></rootfiles></container>')
                z.writestr('book/score.xml', GOOD.read_bytes())
            a, b = run('--json', GOOD), run('--json', mxl)
            self.assertEqual((a.returncode,b.returncode), (0,0))
            self.assertEqual(json.loads(a.stdout),json.loads(b.stdout))

    def test_dangling_voice_reports_errors_human_and_json(self):
        a, b = run(DANGLING), run('--json', DANGLING)
        self.assertEqual((a.returncode, b.returncode), (1,1))
        self.assertIn('P1/m3/n1', a.stdout)
        self.assertEqual([f['code'] for f in json.loads(b.stdout)['findings']], ['dangling-start']*2)

    def test_strict_policies_for_public_engraving_only_score(self):
        self.assertEqual(run(REVIEW).returncode, 0)
        strict = run('--strict', '--json', REVIEW)
        self.assertEqual(strict.returncode, 1)
        self.assertEqual(len(json.loads(strict.stdout)['comparison']), 5)

    def test_invalid_input_and_unsafe_archive_are_actionable(self):
        with TemporaryDirectory() as tmp:
            mxl = Path(tmp) / 'bad.mxl'
            with ZipFile(mxl, 'w') as z:
                z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="../x"/></rootfiles></container>')
            a = run('--json', mxl)
            self.assertEqual(a.returncode,2)
            self.assertIn('rootfile',json.loads(a.stderr)['error'])
        self.assertEqual(run('does-not-exist.xml').returncode,2)
