"""Run the release verification, including independent tiny-sequence oracle."""
import copy
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import experiment
from anchor_diff import METHODS, align, compare, replay

ROOT = Path(__file__).resolve().parent


def subsequences(sequence):
    return {tuple(sequence[i] for i in indices)
            for size in range(len(sequence)+1)
            for indices in itertools.combinations(range(len(sequence)),size)}


def cli(*args):
    return subprocess.run([sys.executable, str(ROOT/'anchor_diff.py'), *map(str,args)], capture_output=True)


class ReleaseTests(unittest.TestCase):
    def test_oracle_and_replay_3969_pairs(self):
        words = [list(x) for n in range(6) for x in itertools.product('ab', repeat=n)]
        subseqs = [subsequences(word) for word in words]
        for i,a in enumerate(words):
            for j,b in enumerate(words):
                lcs = max(map(len,subseqs[i] & subseqs[j]))
                report = compare(a,b)
                optimum = len(a)+len(b)-2*lcs
                self.assertEqual(report['methods']['full']['edits'],optimum)
                for name,result in report['methods'].items():
                    self.assertGreaterEqual(result['edits'],optimum)
                    self.assertEqual(replay(a,report,name),b)

    def test_crossing_repeats_and_ties(self):
        a,b = list('xaaa'),list('aaax')
        result = compare(a,b)['methods']
        self.assertEqual(result['anchor']['extra_edits'],4)
        self.assertEqual(result['anchor']['work']['anchors'],1)
        for n,m in [(96,384),(384,96)]:
            a = ['a'] * n
            b = ['a'] * m
            matches,work = align(a,b,'anchor',1_000_000)
            self.assertEqual(len(matches),min(n,m))
            self.assertEqual(work['anchors'],0)
            self.assertEqual(work['peak_row_width'],min(n,m)+1)
        matched,_ = align(list('ab'),list('ba'),'anchor',10)
        self.assertEqual(matched,[(1,0)])

    def test_corruption_fails_closed(self):
        a,b = ['a\n'],['b\n']
        report = compare(a,b)
        with self.assertRaisesRegex(ValueError,'Source SHA'):
            replay(b,report,'anchor')
        for bad in ([['keep',True]],[['keep',2]],[['insert',['b\n']]],
                    [['delete',1],['insert',['other']]],None):
            broken = copy.deepcopy(report)
            broken['methods']['anchor']['ops'] = bad
            with self.assertRaises(ValueError):
                replay(a,broken,'anchor')

    def test_normal_cli_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            src,dst,report,out = [Path(tmp)/name for name in ('old','new','report','out')]
            src.write_bytes('灯\r\n\r\nsame\rlast'.encode())
            dst.write_bytes('灯\r\nsame\r!\nlast'.encode())
            self.assertEqual(cli('compare',src,dst,'-o',report).returncode,0)
            for name in METHODS:
                proc = cli('replay',src,report,'-o',out,'--method',name)
                self.assertEqual(proc.returncode,0,proc.stderr)
                self.assertEqual(out.read_bytes(),dst.read_bytes())
            src.write_bytes(b'wrong source')
            proc = cli('replay',src,report,'-o',out)
            self.assertEqual(proc.returncode,2)
            self.assertIn(b'SHA-256 mismatch',proc.stderr)
            self.assertEqual(out.read_bytes(),dst.read_bytes())
            self.assertEqual(cli('compare',src,dst,'--method','full','--max-cells','0').returncode,2)
            src.write_bytes(b'\xff')
            self.assertEqual(cli('compare',src,dst).returncode,2)

    def test_postreview_counterexamples_and_evidence(self):
        from postreview import reports
        rows, summary = reports()
        self.assertEqual(rows, (ROOT/'evidence/v3.csv').read_text())
        self.assertEqual(summary, json.loads((ROOT/'evidence/v3.json').read_text()))
        self.assertEqual(summary['crossing']['worst_anchor_extra'], 510)
        self.assertEqual(summary['sequence-counterexample']['nonoptimal_sequence'], 1)

    def test_regenerate_evidence(self):
        probe = subprocess.check_output([sys.executable,str(ROOT/'v0_probe.py')])
        self.assertEqual(probe,(ROOT/'evidence/v0.json').read_bytes())
        output = io.StringIO()
        experiment.run(output)
        self.assertEqual(output.getvalue(),(ROOT/'evidence/v1.csv').read_text())
        demo = cli('compare',ROOT/'examples/before.txt',ROOT/'examples/after.txt')
        self.assertEqual(demo.returncode,0,demo.stderr)
        self.assertEqual(demo.stdout,(ROOT/'examples/report.json').read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
