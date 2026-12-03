import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class ArchiveTests(unittest.TestCase):
    def test_malformed_archive_reports_error_at_user_entry(self):
        template = json.loads((ROOT / 'examples/SARSA.11.json').read_text())
        for field,value in [('weights', []),('weights', {'0': 'bad'}),('weights', {'0':[0,0,True]}),('history', [42])]:
            with self.subTest(field=field,value=value), tempfile.TemporaryDirectory() as temp:
                target = Path(temp)/'malformed.json'
                target.write_text(json.dumps({**template, field:value}))
                result=subprocess.run([sys.executable,'-B',str(ROOT/'car.py'),'inspect',str(target)],capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0)
                self.assertIn('无法运行：损坏的', result.stderr)
                self.assertNotIn('Traceback',result.stderr)

if __name__=='__main__':
    unittest.main()
