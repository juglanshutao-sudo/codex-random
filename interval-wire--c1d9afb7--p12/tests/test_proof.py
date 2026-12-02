"""Black-box tests of the generator and the independent certificate checker."""
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
import unittest

CLI = str(Path(sys.argv.pop(1)).resolve())
ROOT = Path(__file__).resolve().parents[1]
TOOL = [sys.executable, str(ROOT / 'wireproof.py')]

class ProofTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.history, self.report, self.proof = (root / n for n in ('history','report','proof'))

    def gen(self, source):
        self.history.write_bytes(source)
        self.report.write_bytes(subprocess.check_output([CLI, self.history]))
        result = self.call('issue', self.history, self.report)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.proof.write_bytes(result.stdout)

    def call(self, *args):
        return subprocess.run(TOOL + list(args), capture_output=True, timeout=20)

    def verify(self, *flags, expected=0):
        result = self.call('verify', self.history, self.proof, *flags)
        self.assertEqual(result.returncode, expected, (result.stderr, result.stdout[:200]))
        if expected:
            self.assertEqual(result.stdout, b'')
        return result

    def rows(self):
        return [json.loads(row) for row in self.proof.read_bytes().splitlines()]

    def save(self, rows):
        self.proof.write_text(''.join(json.dumps(row) + '\n' for row in rows))

    def test_append_preserves_older_claim_and_accepts_alternative(self):
        source = (ROOT / 'examples/triangle.wire').read_bytes()
        self.gen(source)
        old = self.rows()
        self.assertEqual(old[-1]['path'], [{'id':'a', 'add':0}])
        old_proof = self.proof.read_bytes()
        self.gen(source + b'del a\n')
        self.assertEqual(self.rows()[-1]['path'], [{'id':'c','add':2},{'id':'b','add':1}])
        self.proof.write_bytes(old_proof)
        self.verify(expected=2)
        self.verify('--prefix')
        old[-1]['path'] = [{'id':'c','add':2},{'id':'b','add':1}]
        self.save(old)
        self.verify('--prefix')

    def test_wrong_source_is_rejected_even_when_answers_match(self):
        self.gen(b'vertices 3\nadd a 1 2\nask 0 0\n')
        self.history.write_bytes(b'vertices 3\nadd b 1 2\nask 0 0\n')
        self.assertIn(b'SHA-256', self.verify(expected=2).stderr)

    def test_invalid_witnesses_and_counts(self):
        self.gen((ROOT / 'examples/relay.wire').read_bytes())
        original = self.proof.read_bytes()
        for t, field, value in [
            (5,'path',[{'id':'east','add':0},{'id':'bridge','add':2}]),
            (13,'path',[{'id':'east','add':0}]),
            (13,'path',[{'id':'loop','add':6}]),
            (9,'cut',[0]), (9,'cut',[0,1,5]), (5,'size_u',4),
            (5,'components',2), (5,'active',4), (7,'u',False), (7,'connected',1),
        ]:
            with self.subTest(t=t, field=field, value=value):
                self.proof.write_bytes(original)
                rows = self.rows()
                next(row for row in rows[1:] if row['t'] == t)[field] = value
                self.save(rows)
                self.assertIn(f't={t}'.encode(), self.verify(expected=2).stderr)
        self.proof.write_bytes(original)
        self.save(self.rows()[:-1])
        self.verify(expected=2)

    def test_invalid_raw_report_and_empty_graph(self):
        self.gen(b'vertices 0\n')
        self.verify()
        report = json.loads(self.report.read_bytes())
        report['summary']['events'] = 1
        self.report.write_text(json.dumps(report))
        result = self.call('issue', self.history, self.report)
        self.assertEqual((result.returncode, result.stdout), (2, b''))
        self.proof.write_text('{"events":0,"events":0}\n')
        self.verify(expected=2)

    def test_forward_replay_randomized(self):
        for seed in [13, 66, 403]:
            rng = random.Random(seed)
            ops = ['vertices 19']
            active = set()
            for _ in range(1400):
                key = 'w' + str(rng.randrange(49))
                if rng.random() < .5:
                    if key in active:
                        ops.append('del ' + key)
                        active.remove(key)
                    else:
                        ops.append(f'add {key} {rng.randrange(19)} {rng.randrange(19)}')
                        active.add(key)
                else:
                    op = rng.choice(('ask', 'path'))
                    ops.append(f'{op} {rng.randrange(19)} {rng.randrange(19)}')
            self.gen(('\n'.join(ops) + '\n').encode())
            self.verify()

    def test_history_normalization_and_checker_budget(self):
        self.gen(b'vertices 4\nadd x 1 2\nadd y 2 3\npath 2 3\n')
        self.history.write_bytes(b'vertices 004#n\nadd x 01 2\nadd y 02 3\npath 2 003#ok\n')
        self.verify()
        script = ('import sys; sys.path.insert(0,sys.argv.pop(1)); import wireproof; '
                  'wireproof.MAX_GRAPH_WORK=1; sys.exit(wireproof.main())')
        result = subprocess.run([sys.executable, '-c', script, str(ROOT), 'verify',
                                 self.history, self.proof], capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (3, b''))

    def test_scale(self):
        # 100000 events, a declining bridge forest, and 60000 queries.
        n = 20001
        commands = [f'vertices {n}']
        commands.extend(f'add e{i} {i} {i+1}' for i in range(n-1))
        commands.extend(f'ask 0 {n-1}' for _ in range(20000))
        for i in range(n-2, -1, -1):
            commands.extend([f'del e{i}', f'ask 0 {i+1}'])
        commands.extend('ask 0 0' for _ in range(20000))
        self.gen(('\n'.join(commands)+'\n').encode())
        result = self.verify()
        self.assertEqual(json.loads(result.stdout)['events'], 100000)

if __name__ == '__main__':
    unittest.main()
