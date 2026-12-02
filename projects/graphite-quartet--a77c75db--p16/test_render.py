"""Black-box regression tests for edited scores and the published listening cue."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
FIELDS = "chapter voice start_s length_s motif x_mm y_mm kx ky force".split()


def reject_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


class ScoreRendering(unittest.TestCase):
    def render_fixture(self, placements, seconds=1):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            directory = Path(folder)
            score = json.loads((ROOT/"score"/"work.json").read_text())
            score["chapters"] = [dict(score["chapters"][0],seconds=seconds)]
            (directory/"work.json").write_text(json.dumps(score))
            with (directory/"strokes.tsv").open("w",newline="") as file:
                writer = csv.writer(file, delimiter="\t")
                writer.writerow(FIELDS)
                for voice, start, duration, pressure in placements:
                    writer.writerow(("I",voice,start,duration,"feeler",10,20,1,1,pressure))
            out = directory/"out"
            run = subprocess.run([sys.executable,str(ROOT/"render.py"),"--score",folder,
                                  "--out",str(out),"--wav"], text=True,capture_output=True)
            self.assertEqual(run.returncode,0,run.stderr.splitlines()[-1:] or run.stdout)
            report = json.loads((out/"master.json").read_text(),parse_constant=reject_constant)
            self.assertEqual(run.stderr,"")
            with wave.open(str(out/"graphite-quartet.wav"),"rb") as wav:
                data = np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").reshape(-1,2)
            flac = subprocess.check_output(["ffmpeg","-v","error","-i",str(out/"graphite-quartet.flac"),
                                            "-f","s16le","pipe:1"])
            self.assertEqual(flac, data.tobytes())
            self.assertEqual(len(data),round(seconds*32000))
            return report, data

    def check_silence(self, placements):
        report,data = self.render_fixture(placements)
        self.assertFalse(data.any())
        ch = report["chapters"][0]
        self.assertEqual(report["peak_pcm"],0)
        self.assertEqual(report["master_gain"],1)
        self.assertEqual(ch["rms_dbfs_lr"],[None,None])
        for metric in ("peak_dbfs","centroid_hz","energy_3k_12k_percent"):
            self.assertIsNone(ch[metric],metric)
        self.assertEqual(ch["all_active_s"],0)

    def test_zero_force(self):
        self.check_silence([("HB",0,.62,0)])

    def test_rest_only(self):
        self.check_silence([])

    def test_call_and_response(self):
        report,data = self.render_fixture([("HB",.05,.25,.8),("2H",.6,.23,.7)])
        ch = report["chapters"][0]
        self.assertEqual(ch["voices"],["HB","2H"])
        self.assertEqual(ch["all_active_s"],0)
        self.assertTrue(data[1600:9600].any())
        self.assertTrue(data[19200:26560].any())
        self.assertFalse(data[9600:19200].any())

    def test_fractional_rest(self):
        report,data = self.render_fixture([],seconds=.125)
        self.assertEqual(report["samples_per_channel"],4000)
        self.assertFalse(data.any())

    def test_duet_listening_cue(self):
        with (ROOT/"score"/"strokes.tsv").open() as f:
            rows=[r for r in csv.DictReader(f,delimiter="\t") if r["chapter"]=="II"]
        def times(r):
            start=round(12000+1000*float(r["start_s"]))
            return start,start+round(1000*float(r["length_s"]))
        pairs=[]
        for a in (times(r) for r in rows if r["voice"]=="HB"):
            for b in (times(r) for r in rows if r["voice"]=="2H"):
                start,end=max(a[0],b[0]),min(a[1],b[1])
                if start<end:
                    pairs.append((start,end))
        self.assertEqual(min(pairs),(13280,13920))
        self.assertIn((18230,19920),pairs)
        self.assertIn("13.28–13.92",(ROOT/"README.md").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
