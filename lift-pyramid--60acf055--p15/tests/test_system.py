"""Regression tests for the on-disk CLI and phase-sensitive coefficient semantics."""
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from v0.probe import lift as oracle


class Lifting(unittest.TestCase):
    def test_reference_coefficients(self):
        self.assertTrue((ROOT / 'pyramid.py').exists(), 'Missing packed lifting implementation')
        from pyramid import forward, inverse
        for n in range(1, 8):
            for x in itertools.product(range(-1, 2), repeat=n):
                interleaved = oracle(x)
                expected = interleaved[::2] + interleaved[1::2]
                self.assertEqual(forward(x), expected)
                self.assertEqual(inverse(expected), list(x))

    def test_images_at_every_depth(self):
        from pyramid import analyze, synthesize, max_depth
        for w, h in itertools.product(range(1, 9), repeat=2):
            for pixels in ([[17]*w for _ in range(h)],
                           [[int((x,y) == (w-1,h-1)) for x in range(w)] for y in range(h)],
                           [[((-1)**(x+y))*(11*y+3*x+2)**5 for x in range(w)] for y in range(h)]):
                for depth in range(max_depth(h, w)+1):
                    p = analyze(pixels, depth)
                    self.assertEqual(synthesize(p), pixels)
                    for stop in range(1, depth+1):
                        baseline = analyze(pixels, stop)
                        bh, bw = baseline['levels'][-1]['low_shape']
                        self.assertEqual(synthesize(p, stop), [r[:bw] for r in baseline['packed'][:bh]])

    def test_hand_computed_2d_layout(self):
        from pyramid import analyze
        # Input 0,4 / 2,10 -> row split 2,4 / 6,8 -> column split 4,6 / 4,4.
        self.assertEqual(analyze([[0,4],[2,10]], 1)['packed'], [[4,6],[4,4]])


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
    def run_cli(self, *args, success=True):
        cmd = [sys.executable, '-B', str(ROOT/'lift.py'), *map(str,args)]
        p = subprocess.run(cmd, cwd=self.dir, capture_output=True, text=True)
        if success:
            self.assertEqual(p.returncode, 0, p.stderr)
        else:
            self.assertNotEqual(p.returncode, 0)
            self.assertNotIn('Traceback',p.stderr)
        return p
    def read(self, file):
        return json.loads((self.dir/file).read_text())
    def test_chain_with_edit_and_residual(self):
        src = [[0,4],[2,10]]
        (self.dir/'src.json').write_text(json.dumps(src))
        self.run_cli('encode','src.json','p.json','--levels','1')
        self.run_cli('decode','p.json','restored.json')
        self.assertEqual(self.read('restored.json'), src)
        self.run_cli('band','p.json','1:HL','hl.json')
        self.assertEqual(self.read('hl.json'), [[6]])
        self.run_cli('edit','p.json','changed.json','--drop','1:HH','--set','1:HL:0:0:2')
        self.run_cli('decode','changed.json','changed-image.json')
        actual = self.read('changed-image.json')
        self.assertEqual(actual, [[1,3],[5,7]])
        self.run_cli('diff','src.json','changed-image.json','diff.json')
        report = self.read('diff.json')
        self.assertEqual(report['residual'], [[1,-1],[3,-3]])
        self.assertEqual((report['changed'],report['sse'],report['max_abs']), (4,20,3))
        self.assertEqual(self.read('p.json')['packed'], [[4,6],[4,4]])
        p = self.run_cli('edit','p.json','p.json','--drop','1:HH',success=False)
        self.assertIn('exist',p.stderr)
        self.assertEqual(self.read('p.json')['packed'], [[4,6],[4,4]])
    def test_openjpeg_approximation_files_and_edits(self):
        from pyramid import analyze
        cases = json.loads((ROOT/'tests/openjpeg-ll.json').read_text())
        rows_first_differences = 0
        for i,case in enumerate(cases):
            source = case['source']
            stages = case['approximations']
            src, pyramid = f's{i}.json',f'p{i}.json'
            (self.dir/src).write_text(json.dumps(source))
            self.run_cli('encode',src,pyramid,'--levels',len(stages),'--axis-order','columns-first')
            self.assertEqual(self.read(pyramid)['format'],'lift-pyramid/2')
            self.assertEqual(self.read(pyramid)['axis_order'],'columns-first')
            for scale,expected in enumerate([source]+stages):
                out = f'r{i}-{scale}.json'
                self.run_cli('decode',pyramid,out,'--scale',scale)
                self.assertEqual(self.read(out),expected)
                if scale:
                    old = analyze(source,scale)
                    h,w = old['levels'][-1]['low_shape']
                    rows_first_differences += sum(a!=b for row,r in zip(old['packed'][:h],expected)
                                                  for a,b in zip(row[:w],r))
            self.run_cli('edit',pyramid,f'e{i}.json','--drop','1:HH')
            self.run_cli('decode',f'e{i}.json',f'edited{i}.json')
            edited = self.read(f'edited{i}.json')
            self.assertNotEqual(edited,source)
            self.assertEqual(analyze(edited,len(stages),axis_order='columns-first')['packed'],
                             self.read(f'e{i}.json')['packed'])
        self.assertGreater(rows_first_differences,0)

    def test_reject_ambiguous_axis_order(self):
        (self.dir/'s.json').write_text('[[1,2],[3,4]]')
        self.run_cli('encode','s.json','p.json')
        p = self.read('p.json')
        for i,(version,order) in enumerate([('lift-pyramid/1','columns-first'),
                                            ('lift-pyramid/2','diagonal'),('lift-pyramid/2',None)]):
            p.update(format=version,axis_order=order)
            (self.dir/'mixed.json').write_text(json.dumps(p))
            self.run_cli('decode','mixed.json',f'o{i}.json',success=False)

    def test_binary_pgm(self):
        for maxval, raster in [(255,b'# \n'),(65535,bytes.fromhex('0023ffff0100'))]:
            (self.dir/'in.pgm').write_bytes(f'P5\n# hello\n3 1\n{maxval}\n'.encode()+raster)
            self.run_cli('encode','in.pgm',f'p{maxval}.json')
            self.run_cli('decode',f'p{maxval}.json',f'out{maxval}.pgm')
            output = (self.dir/f'out{maxval}.pgm').read_bytes()
            self.assertEqual(output, f'P5\n3 1\n{maxval}\n'.encode()+raster)
    def test_maxval_comment_preserves_binary_raster(self):
        from imageio53 import read_pgm
        for ending in (b'\n', b'\r', b'\r\n'):
            for first in (0, 9, 10, 13, 32, 35, 255):
                data = b'P5\n1 1\n255# maxval'+ending+bytes([first])
                self.assertEqual(read_pgm(data), ([[first]],255))
            data = b'P5\n1 1\n4095# maxval'+ending+b'\x01\x23'
            self.assertEqual(read_pgm(data), ([[291]],4095))
        with self.assertRaises(ValueError):
            read_pgm(b'P5\n1 1\n255# unterminated')

    def test_bad_files(self):
        for i, raw in enumerate(['[[true]]','[[1],[2,3]]','[]','[[1.25]]']):
            (self.dir/'bad.json').write_text(raw)
            self.run_cli('encode','bad.json',f'out{i}.json',success=False)
            self.assertFalse((self.dir/f'out{i}.json').exists())
        (self.dir/'bad.pgm').write_bytes(b'P5\n2 1\n1\n\x00')
        self.run_cli('encode','bad.pgm','out.json',success=False)
        (self.dir/'ok.json').write_text('[[1,2,3]]')
        self.run_cli('encode','ok.json','p.json')
        self.run_cli('edit','p.json','out.json','--drop','1:LH',success=False)
        self.run_cli('decode','p.json','out.json','--scale','3',success=False)
        invalid = self.read('p.json')
        invalid['levels'][0]['low_shape'] = [999,2]
        (self.dir/'broken.json').write_text(json.dumps(invalid))
        self.run_cli('decode','broken.json','out.json',success=False)
        self.assertFalse((self.dir/'out.json').exists())


if __name__ == '__main__':
    unittest.main()
