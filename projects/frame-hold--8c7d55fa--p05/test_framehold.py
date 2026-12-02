"""Public CLI contracts. Each case gets isolated source and delivery directories."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class FrameHoldCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "source"
        self.src.mkdir()
        self.name = "sh010_v02.beauty.%04d.png"
        self.plan = self.root / "plan.json"
        self.out = self.root / "review"
        self.first = self.src / (self.name % 1001)
        self.last = self.src / (self.name % 1004)
        self.first.write_bytes(b'first')
        self.last.write_bytes(b'last')

    def cli(self, *args, want=0):
        proc = subprocess.run([sys.executable, str(HERE / 'framehold.py'), *map(str, args)],
                              text=True, capture_output=True)
        self.assertEqual(proc.returncode, want, (args, proc.stderr, proc.stdout))
        self.assertNotIn("Traceback", proc.stderr)
        return proc.stdout

    def sequence(self, cmd, *args, span="1001:1004", want=0):
        return self.cli(cmd, self.src, self.name, span, *args, want=want)

    def makeplan(self, *args, want=0):
        return self.sequence("plan", self.plan, *args, want=want)

    def apply(self, want=0):
        return self.cli("apply", self.plan, self.src, self.out, want=want)

    def test_audit(self):
        (self.src / "sh010_v02.depth.1002.png").write_bytes(b'x')
        result = json.loads(self.sequence("audit", "--json", want=3))
        self.assertEqual(result['missing'], [[1002, 1003]])
        self.assertEqual(result['present'], 2)
        self.assertEqual(result['issues'], [])

    def test_byte_exact_mixed_and_verify(self):
        self.makeplan('--hold', '--map', '1003=1004')
        self.apply()
        m = json.loads((self.out / 'manifest.json').read_text())
        rows = [(row['frame'], row['operation'], row['source']) for row in m['frames']]
        self.assertEqual(rows, [(1001,'copy',1001),(1002,'hold',1001),
                                (1003,'remap',1004),(1004,'copy',1004)])
        self.assertEqual([f.read_bytes() for f in sorted((self.out/'frames').iterdir())],
                         [b'first',b'first',b'last',b'last'])
        self.assertEqual(self.first.read_bytes(), b'first')
        self.cli('verify', self.out)
        (self.out / 'frames' / (self.name % 1002)).write_bytes(b'last')
        self.cli('verify', self.out, want=2)

    def test_leading_gap(self):
        self.sequence('plan', self.plan, '--hold', span='1000:1004', want=2)
        self.assertFalse(self.plan.exists())
        self.sequence('plan', self.plan, '--hold', '--map', '1000=1004', span='1000:1004')
        self.apply()

    def test_stale_sources_or_inventory(self):
        for change in ('replace','add','delete'):
            with self.subTest(change=change):
                self.makeplan('--hold')
                extra = self.src / (self.name % 1002)
                if change == 'replace':
                    self.first.write_bytes(b'blend')
                elif change == 'add':
                    extra.write_bytes(b'new')
                else:
                    self.first.unlink()
                self.apply(want=2)
                self.assertFalse(self.out.exists())
                self.first.write_bytes(b'first')
                extra.unlink(missing_ok=True)
                self.plan.unlink()

    def test_destinations(self):
        self.makeplan('--hold')
        self.makeplan('--hold', want=2)
        self.out.mkdir()
        self.apply(want=2)
        self.assertEqual(list(self.out.iterdir()), [])
        self.cli('apply', self.plan, self.src, self.src/'more', want=2)
        self.sequence('plan', self.src/'oops.json', '--hold', want=2)

    def test_policy(self):
        for options in ([], ['--hold','--map','1001=1004'], ['--map','1002=1003'],
                        ['--hold','--map','1003=1001','--map','1003=1004']):
            self.makeplan(*options, want=2)
        self.assertFalse(self.plan.exists())

    def test_unsafe_input(self):
        wrong = self.src/'sh010_v02.beauty.01002.png'
        wrong.write_bytes(b'x')
        self.assertTrue(json.loads(self.sequence('audit', '--json', want=2))['issues'])
        self.makeplan('--hold', want=2)
        wrong.unlink()
        self.last.unlink()
        self.last.symlink_to(self.first)
        self.makeplan('--hold', want=2)
        self.last.unlink()
        self.last.touch()
        self.makeplan('--hold', want=2)

    def test_edited_manifest(self):
        self.makeplan('--hold')
        m = json.loads(self.plan.read_text())
        m['frames'][1]['source'] = 1004
        self.plan.write_text(json.dumps(m))
        self.apply(want=2)
        self.assertFalse(self.out.exists())

    def test_reconcile_returned_render(self):
        self.makeplan('--hold', '--map', '1003=1004')
        self.apply()
        self.first.write_bytes(b'changed')
        (self.src / (self.name % 1002)).write_bytes(b'new')
        self.last.unlink()
        r = json.loads(self.cli('reconcile', self.out, self.src, '--json', want=3))
        self.assertEqual(r['recovered'], [[1002, 1002]])
        self.assertEqual(r['still_missing'], [[1003, 1003]])
        self.assertEqual(r['changed_originals'], [[1001, 1001]])
        self.assertEqual(r['lost_originals'], [[1004, 1004]])
        self.assertEqual(r['affected_outputs'], [[1001, 1004]])
        self.cli('verify', self.out)

    def test_two_concurrent_packages(self):
        self.makeplan('--hold')
        command = [sys.executable, str(HERE / 'framehold.py'), 'apply', str(self.plan),
                   str(self.src), str(self.out)]
        processes = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                     for _ in range(2)]
        for proc in processes:
            proc.communicate()
        self.assertEqual(sorted(p.returncode for p in processes), [0, 2])
        self.assertEqual(list(self.root.glob('.framehold-*')), [])
        self.cli('verify', self.out)

    def test_returned_original_changes_following_holds(self):
        self.makeplan('--hold')
        self.apply()
        (self.src / (self.name % 1002)).write_bytes(b'late')
        result = json.loads(self.cli('reconcile', self.out, self.src, '--json', want=3))
        self.assertEqual(result['affected_outputs'], [[1002, 1003]])
