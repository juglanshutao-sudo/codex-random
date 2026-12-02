from array import array
import copy
import json
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from compare_takes import compare
from foley import compile_score, ScoreError


class Stems(unittest.TestCase):
    def test_real_scene_recombines(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for source in sorted(Path("scores").glob("*.json")):
                take = root/source.stem
                sheet = compile_score(source,take,all_stems=True)
                with wave.open(str(take/"master.wav")) as f:
                    original = [x[0] for x in struct.iter_unpack("<h",f.readframes(f.getnframes()))]
                summed = array("d",[0.])*len(original)
                for cue in sheet["cues"]:
                    raw = (take/cue["stem"]).read_bytes()
                    self.assertEqual(struct.unpack_from("<I",raw,4)[0],len(raw)-8)
                    self.assertEqual(raw[48:52],b"data")
                    samples = [x[0] for x in struct.iter_unpack("<f",raw[56:])]
                    self.assertEqual(len(samples),len(original))
                    self.assertFalse(any(samples[:2*cue["start_frame"]]))
                    self.assertFalse(any(samples[2*cue["end_frame"]:]))
                    for i,x in enumerate(samples):
                        summed[i] += x
                err = max(abs(round(x*32767)-y) for x,y in zip(summed,original))
                print(f"{source.name}: {len(sheet['cues'])} stems, {len(original)//2} frames, max delta {err} PCM16 LSB")
                self.assertLessEqual(err,1)

    def test_selection_and_timing_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            source = Path("scores/last-key.json")
            before = compile_score(source,p/"first",["iron"])
            self.assertEqual([q.name for q in (p/"first/stems").iterdir()],["iron.wav"])
            spec = json.loads(source.read_text())
            next(c for c in spec["cues"] if c["id"]=="door")["ms"] += 670
            (p/"edit.json").write_text(json.dumps(spec))
            after = compile_score(p/"edit.json",p/"second")
            rows = {r["id"]:r for r in compare(before,after)["changed_cues"]}
            self.assertEqual(rows["iron"]["start_delta_frames"],16080)
            self.assertIn("ms", rows["door"]["edited_controls"])
            self.assertEqual(rows["iron"]["edited_controls"],[])
            self.assertNotIn("mist",rows)
            with self.assertRaises(ScoreError):
                compile_score(source,p/"bad",["nope"])
            self.assertFalse((p/"bad").exists())
