from array import array
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT=Path(__file__).resolve().parents[1]


class RehearsalTest(unittest.TestCase):
    def test_compound_meter_count_in_and_rest(self):
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'count.rhythm'
            source.write_text('title: Cue\nvoices: Clap\nmeter: 6/8\ntempo: 120\nr4. 4.\n')
            for ext in ('mid','wav'):
                out=source.with_suffix('.'+ext)
                cmd=[sys.executable,'-B',ROOT/'barograph.py',source,out]
                run=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(run.returncode,0,run.stderr)
                if ext=='mid':
                    self.assertTrue(out.read_bytes().startswith(b'MThd'))
                    self.assertEqual(out.read_bytes().count(b'MTrk'),3)
                else:
                    with wave.open(str(out),'rb') as wav:
                        sr=wav.getframerate()
                        self.assertEqual(wav.getnchannels(),2)
                        self.assertEqual(wav.getnframes(),sr*3)
                        data=array('h',wav.readframes(wav.getnframes()))
                        if sys.byteorder!='little':
                            data.byteswap()
                    music,beat=data[::2],data[1::2]
                    self.assertFalse(any(music[:round(sr*2.25)]))
                    self.assertTrue(any(music[round(sr*2.25):]))
                    for t in (0,.75,1.5,2.25):
                        self.assertTrue(any(beat[round(t*sr):round((t+.04)*sr)]))
                    self.assertFalse(any(beat[sr//4:sr//2]))
