from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from calendar_patch import audit, snapshot

ROOT = Path(__file__).resolve().parent
BEFORE = ROOT / 'examples/before.rss'
AFTER = ROOT / 'examples/after.rss'


def cli(*args):
    return subprocess.run([sys.executable, '-B', str(ROOT / 'calendar_patch.py'), *args],
                          capture_output=True, text=True)


class CliTests(unittest.TestCase):
    def test_demo(self):
        report = audit(BEFORE, AFTER)
        self.assertEqual(set(report['counts'].values()), {1})
        self.assertEqual(len(report['counts']), 7)
        self.assertEqual(report['attention'], 3)
        self.assertEqual((report['old']['items'], report['new']['items']), (7,7))

    def test_check_exit_and_json(self):
        run = cli(BEFORE, AFTER, '--json', '--check')
        self.assertEqual(run.returncode, 1)
        self.assertEqual(json.loads(run.stdout)['attention'], 3)
        self.assertEqual(cli(BEFORE, BEFORE, '--check').returncode, 0)

    def test_broken_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'input.rss'
            for xml in ('<rss', '<feed/>', '<rss version="2.0"><channel/><channel/></rss>',
                        '<!DOCTYPE rss [<!ENTITY a "test">]><rss version="2.0"><channel/></rss>'):
                path.write_text(xml)
                run = cli(path, BEFORE)
                self.assertEqual((run.returncode,run.stdout), (2,''))
                self.assertIn(str(path),run.stderr)

    def test_namespaced_and_malformed_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample.rss'
            path.write_text('<rss version="2.0" xmlns:x="urn:test"><channel><item><x:guid>extension</x:guid>'
                            '<guid>a</guid><guid>b</guid><enclosure url="relative.mp3"/></item></channel></rss>')
            items,_ = snapshot(path)
            self.assertEqual(items[0].guids, ('a','b'))
            self.assertEqual(items[0].issues, ('invalid-enclosure','multiple-guid'))
            self.assertEqual(audit(path,path)['counts'], {'review':1})


if __name__ == '__main__':
    unittest.main()
