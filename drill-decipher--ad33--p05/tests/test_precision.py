import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class FixedPointJSON(unittest.TestCase):
    def test_literal_and_string_cli_paths(self):
        template = (ROOT/'examples/precision-number.json').read_text()
        with TemporaryDirectory() as cache:
            work = Path(cache)
            conf = work/'config.json'
            for i, (token, expected) in enumerate([
                    ('0.0000001', 0), ('0.000000000000000001', 0),
                    ('0.0000000000000000001', 2), ('0.0000001e0', 2),
                    ('-0.0000001', 2)]):
                reports = []
                for label, value in [('number',token), ('string',json.dumps(token))]:
                    conf.write_text(template.replace(':0.0000001', ':'+value))
                    out = work/f'{label}-{i}'
                    run = subprocess.run([sys.executable,'-B',str(ROOT/'decipher.py'),
                        str(ROOT/'examples/legacy.drl'),str(conf),'--out',str(out)],capture_output=True)
                    self.assertEqual(run.returncode,expected,(token,run.stderr))
                    reports.append((out/'report.json').read_bytes())
                self.assertEqual(*reports)

if __name__ == '__main__':
    unittest.main()
