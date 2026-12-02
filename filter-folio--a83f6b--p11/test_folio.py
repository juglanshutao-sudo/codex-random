"""Hand-computed constraints, export checks and project round trips."""
import unittest
import numpy as np
from solver import solve, decode, encode

class InverseTests(unittest.TestCase):
    def test_hand_calculations(self):
        cases = [
            ([[1,0,0],[0,.5,.5]], [.25,.75], [1,1,1], [.25,.75]),
            ([[1,0,0],[0,.5,.5]], [1,0], [0,1,1], [0,0]),
            ([[1,0,0],[1,0,0]], [0,1], [1,1,1], [.5,.5]),
            ([[.8,.2,0],[.2,.8,0]], [1,0], [1,1,1], [.8,.2]),
        ]
        for matrix, target, high, expected in cases:
            with self.subTest(matrix=matrix,target=target):
                rgb = solve(np.array([target]), np.array(matrix), np.zeros(3), np.array(high))
                np.testing.assert_allclose(rgb @ np.array(matrix).T, [expected], atol=1e-10)
                self.assertTrue(np.all((rgb>=0)&(rgb<=high)))

    def test_neutral_and_srgb(self):
        levels=np.array([[.02,.02],[.65,.65]])
        rgb=solve(levels,np.array([[.9,.07,.03],[.1,.67,.23]]),np.zeros(3),np.ones(3))
        np.testing.assert_allclose(rgb, np.repeat(levels[:,:1],3,axis=1),atol=1e-10)
        np.testing.assert_array_equal(encode(decode(np.arange(256))), np.arange(256))

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

CLI=Path(__file__).with_name('folio.py')
class WorkflowTests(unittest.TestCase):
    def run_cli(self,*args,good=True):
        proc=subprocess.run([sys.executable,str(CLI),*map(str,args)],capture_output=True,text=True)
        if good:
            self.assertEqual(proc.returncode,0,proc.stderr)
        else:
            self.assertNotEqual(proc.returncode,0)
        return proc

    def test_project_reopens_and_conflicts_preserve_files(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            src=root/'art.png'
            Image.new('L',(2,1),128).save(src)
            project=root/'folio'
            self.run_cli('new',src,src,project,'--preset','ideal')
            src.unlink()
            self.run_cli('render',project,root/'output')
            original=(root/'output/composite.png').read_bytes()
            self.run_cli('render',project,root/'output',good=False)
            self.assertEqual(original,(root/'output/composite.png').read_bytes())
            self.assertEqual(Image.open(root/'output/composite.png').getpixel((0,0)),(128,128,128))
            conf=project/'folio.json'
            settings=json.loads(conf.read_text())
            settings['matrix'][0]=[0,0,0]
            conf.write_text(json.dumps(settings))
            self.run_cli('render',project,root/'broken',good=False)
            self.assertFalse((root/'broken').exists())

    def test_different_sizes_and_color_images(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            Image.new('L',(2,2)).save(root/'a.png')
            for mode,size in [('L',(2,3)),('RGB',(2,2))]:
                Image.new(mode,size).save(root/'b.png')
                self.run_cli('new',root/'a.png',root/'b.png',root/'p',good=False)
                self.assertFalse((root/'p').exists())

class InputContractTests(unittest.TestCase):
    def run_command(self,script,*args):
        return subprocess.run([sys.executable,'-B',str(CLI.with_name(script)),*map(str,args)],
                              capture_output=True,text=True)

    def test_filter_numbers_are_json_numbers(self):
        with TemporaryDirectory() as td:
            root=Path(td)
            Image.new('L',(1,1),45).save(root/'gray.png')
            project=root/'p'
            self.run_command('folio.py','new',root/'gray.png',root/'gray.png',project)
            proof=root/'good'
            self.run_command('folio.py','render',project,proof)
            for value in ('0.92',True):
                conf=json.loads((project/'folio.json').read_text())
                conf['matrix'][0]=[value,.065,.015] if isinstance(value,str) else [value,0,0]
                (project/'folio.json').write_text(json.dumps(conf))
                report=json.loads((proof/'report.json').read_text())
                report['profile']=conf
                (proof/'report.json').write_text(json.dumps(report))
                for result in (self.run_command('folio.py','render',project,root/'bad'),
                               self.run_command('verify.py',project,proof)):
                    self.assertNotEqual(result.returncode,0)
                    self.assertIn('matrix[0][0]',result.stderr)
                    self.assertNotIn('Traceback',result.stderr)
                self.assertFalse((root/'bad').exists())

    def test_true_packed_2_bit_png(self):
        import struct,zlib
        def chunk(tag,data):
            return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data))
        data=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',4,1,2,0,0,0,0))+
              chunk(b'IDAT',zlib.compress(b'\x00\x1b'))+chunk(b'IEND',b''))
        with TemporaryDirectory() as td:
            root=Path(td)
            packed=root/'packed.png'
            packed.write_bytes(data)
            with Image.open(packed) as im:
                self.assertEqual(im.tobytes(),bytes([0,85,170,255]))
                im.save(root/'gray8.png')
            project=root/'p'
            self.run_command('folio.py','new',root/'gray8.png',root/'gray8.png',project)
            proof=root/'proof'
            self.run_command('folio.py','render',project,proof)
            (project/'red.png').write_bytes(data)
            for result in (self.run_command('folio.py','new',packed,packed,root/'bad'),
                           self.run_command('folio.py','render',project,root/'bad2'),
                           self.run_command('verify.py',project,proof)):
                self.assertNotEqual(result.returncode,0)
                self.assertIn('8-bit',result.stderr)
                self.assertNotIn('Traceback',result.stderr)
