import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from safe_outputs import aliases, output_group

class OutputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name); self.src=self.base/'source'; self.ck=self.base/'checkpoint'
        Image.fromarray(np.full((36,25),42,dtype='uint8')).save(self.src,format='PNG')
        result=self.run_cli('part',self.src,'--out',self.base/'first','--until',17,'--state-out',self.ck)
        self.assertEqual(result.returncode,0,result.stderr)

    def run_cli(self,*args):
        return subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('strip_lab.py')),*map(str,args)],capture_output=True,text=True)

    def test_all_checkpoint_aliases_keep_input_bytes(self):
        originals=[p.read_bytes() for p in (self.src,self.ck)]
        for target in (self.src,self.ck):
            hard=self.base/'hard'; sym=self.base/'sym'; os.link(target,hard); sym.symlink_to(target)
            for alias in (target,hard,sym):
                for port in ('--out','--state-out'):
                    args=['part',self.src,'--resume',self.ck,'--out',self.base/'unused','--state-out',self.base/'also-unused']
                    args[args.index(port)+1]=alias
                    proc=self.run_cli(*args)
                    self.assertEqual(proc.returncode,2,proc.stderr)
                    self.assertEqual(originals,[p.read_bytes() for p in (self.src,self.ck)])
                    self.assertFalse((self.base/'unused').exists()); self.assertFalse((self.base/'also-unused').exists())
            hard.unlink(); sym.unlink()

    def test_output_outputs_and_compare_csv_hardlinks(self):
        out=self.base/'out'; out.mkdir(); a=out/'carry.png'; b=out/'reset.png'; a.write_bytes(b'proof');os.link(a,b)
        self.assertTrue(aliases(a,b));self.assertEqual(self.run_cli('part',self.src,'--out',a,'--state-out',b).returncode,2)
        self.assertEqual(self.run_cli('compare',self.src,'--out',out).returncode,2); self.assertEqual(a.read_bytes(),b'proof');b.unlink()
        os.link(self.src,out/'measurements.csv'); old=self.src.read_bytes()
        self.assertEqual(self.run_cli('compare',self.src,'--out',out).returncode,2);self.assertEqual(self.src.read_bytes(),old);self.assertEqual(a.read_bytes(),b'proof')

    def test_failed_final_replace_restores_existing_outputs(self):
        a=self.base/'a'; b=self.base/'b'; a.write_bytes(b'old-a'); b.write_bytes(b'old-b'); real=os.replace
        def fail(src,dst):
            if dst==b: raise OSError('simulated commit failure')
            real(src,dst)
        with self.assertRaises(OSError), patch('safe_outputs.os.replace',side_effect=fail):
            with output_group([], [a,b]) as files:
                files[a].write_bytes(b'new-a'); files[b].write_bytes(b'new-b')
        self.assertEqual(a.read_bytes(),b'old-a');self.assertEqual(b.read_bytes(),b'old-b')
