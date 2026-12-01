import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]


def execute(script,*args):
    return subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],capture_output=True,text=True)


class ListeningExport(unittest.TestCase):
    def test_reference_never_changes_region_choice_and_clip_is_sample_aligned(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            mix = ROOT/'examples/shifted/mix.wav'
            ref = ROOT/'examples/shifted/truth/wood.wav'
            export = base/'export'
            p = execute('stems.py','separate',ROOT/'evidence/v1/bench/dictionary.npz',mix,export)
            self.assertEqual(p.returncode,0,p.stderr)
            manifests = []
            for name, extra in [('blind',[]),('truth',['--reference',ref])]:
                dest = base/name
                p = execute('audition.py',export,mix,dest,'--source','wood','--seconds','.73',*extra)
                self.assertEqual(p.returncode,0,p.stderr)
                manifests.append(json.loads((dest/'cues.json').read_text()))
            regions = manifests[0]['regions']
            self.assertEqual(set(regions),{'ambiguity','mismatch'})
            self.assertEqual(regions,manifests[1]['regions'])
            for mode,r in regions.items():
                cut = slice(r['start_sample'],r['end_sample'])
                estimates = wavfile.read(export/'wood.wav')[1]
                np.testing.assert_array_equal(wavfile.read(base/'truth'/mode/'estimate.wav')[1],estimates[cut])
                original = wavfile.read(ref)[1].astype(float)/32768
                np.testing.assert_array_equal(wavfile.read(base/'truth'/mode/'reference.wav')[1],original[cut])
                self.assertEqual(r['end_sample']-r['start_sample'],8760)

    def test_old_export_falls_back_to_ambiguity_and_rejects_unrelated_mix(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td)/'out'
            src = ROOT/'evidence/v1/bench/round'
            p = execute('audition.py',src,ROOT/'examples/crossing/mix.wav',dest,'--source','reed')
            self.assertNotEqual(p.returncode,0)
            self.assertFalse(dest.exists())
            p = execute('audition.py',src,ROOT/'examples/round/mix.wav',dest,'--source','reed')
            self.assertEqual(p.returncode,0,p.stderr)
            report = json.loads((dest/'cues.json').read_text())
            self.assertEqual(list(report['regions']),['ambiguity'])
