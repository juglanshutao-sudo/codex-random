import contextlib
import io
import json
import random
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from compare import compare
from delivery import checked_manifest, export, rebuild, verify
from examples.make_demo import make, write
from index00 import main
from pcm import Invalid, SECTOR as S, inspect
from sheet import read_sheet


class Attribution(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        make(self.root)
        self.one = self.root / "image.cue"
        self.split = self.root / "split.cue"

    def cue(self, body, name="test.cue"):
        path = self.root / name
        path.write_text(body)
        return path

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main([str(a) for a in args])
        return status, stdout.getvalue(), stderr.getvalue()

    def test_cross_file_capture_and_exact_tail(self):
        d = read_sheet(self.split).ledger
        self.assertEqual([(r["source"], r["source_start"], r["frames"]) for r in d["spans"]],
                         [("side A.wav",0,40*S), ("side A.wav",40*S,9*S), ("side B.wav",0,56*S+13)])
        self.assertTrue(compare(read_sheet(self.one), read_sheet(self.split))["equivalent"])

    def test_three_ownership_policies_rebuild(self):
        for policy, gap_owner in [("previous","track-01.wav"), ("next","track-02.wav"),
                                  ("separate","pregap-02.wav")]:
            music = read_sheet(self.split, policy)
            directory = self.root / policy
            manifest = export(music, directory)
            self.assertEqual(manifest["spans"][1]["output"], gap_owner)
            self.assertEqual(verify(music, directory, checked_manifest(directory)), manifest["pcm_sha256"])
            dest = self.root / (policy+".wav")
            rebuild(directory, dest)
            self.assertEqual(dest.read_bytes(), (self.root/"sound-check.wav").read_bytes())

    def test_declared_pregap_equals_recorded_zero_audio_only(self):
        p = self.root
        write(p/"zero.wav", bytes(3*S*4))
        write(p/"short.wav", bytes(2*S*4))
        prefix = ' WAVE\nTRACK 01 AUDIO\nINDEX 01 00:00:00\nTRACK 02 AUDIO\n'
        a = self.cue('FILE "zero.wav"'+prefix+'INDEX 00 00:00:01\nINDEX 01 00:00:02', "zero.cue")
        b = self.cue('FILE "short.wav"'+prefix+'PREGAP 00:00:01\nINDEX 01 00:00:01')
        report = compare(read_sheet(a), read_sheet(b))
        self.assertTrue(report["audio_equal"])
        self.assertFalse(report["equivalent"])
        self.assertEqual(report["index_differences"], [dict(track=2,index=0,left=S,right=None)])
        self.assertEqual(report["intervals"][1]["right"]["role"], "synthetic-pregap")
        self.assertIsNone(report["intervals"][1]["right"]["source_frame"])

    def test_declared_then_recorded_first_gap(self):
        a = self.cue('FILE "sound-check.wav" WAVE\nTRACK 01 AUDIO\nPREGAP 00:00:01\nINDEX 00 00:00:00\nINDEX 01 00:00:02')
        d = read_sheet(a).ledger
        self.assertEqual([s["output"] for s in d["spans"]], ["lead-in.wav","lead-in.wav","track-01.wav"])
        self.assertEqual([s["disc_start"] for s in d["spans"]], [0,S,3*S])
        directory = self.root/"delivery"
        manifest = export(read_sheet(a), directory)
        self.assertEqual(rebuild(directory, self.root/"rebuilt.wav"), manifest["pcm_sha256"])

    def test_changed_sample_at_source_and_output_coordinate(self):
        loc = 30001
        path = self.root / "side B.wav"
        audio = inspect(path)
        with path.open("r+b") as f:
            f.seek(audio.offset + loc*4 + 2)
            f.write(b"\xfe\x7f")
        res = compare(read_sheet(self.one), read_sheet(self.split))
        err = res["first_pcm_difference"]
        self.assertEqual((err["channel"], err["disc_frame"], err["right"]["source_frame"],
                          err["right_value"]), ("R", 49*S+loc, loc, 32766))
        self.assertEqual(self.run_cli("compare", self.one, self.split)[0], 1)

    def test_tail_only_and_topology_only(self):
        path = self.root / "side B.wav"
        with wave.open(str(path)) as f:
            pcm = f.readframes(f.getnframes())
        write(path, pcm[:-4])
        r = compare(read_sheet(self.one), read_sheet(self.split))
        self.assertEqual((r["intervals"][-1]["audio"], r["intervals"][-1]["frames"]), ("left-only",1))
        shifted = self.cue(self.one.read_text().replace("00:00:40","00:00:41"))
        r = compare(read_sheet(self.one), read_sheet(shifted))
        self.assertTrue(r["audio_equal"])
        self.assertFalse(r["attribution_equal"])

    def test_corrupt_delivery_no_partial_rebuild(self):
        directory = self.root/"delivery"
        music = read_sheet(self.one)
        manifest = export(music, directory)
        path = directory/"track-02.wav"
        with path.open("r+b") as f:
            f.seek(inspect(path).offset+2)
            f.write(b"\x33\x22")
        with self.assertRaisesRegex(Invalid, "channel R"):
            verify(music, directory, manifest)
        dest = self.root/"failed.wav"
        self.assertEqual(self.run_cli("rebuild",directory,dest)[0], 2)
        self.assertFalse(dest.exists())
        self.assertEqual(self.run_cli("export",self.one,directory)[0], 2)
        self.assertTrue(path.exists())

    def test_manifest_cannot_redirect_to_external_file(self):
        directory = self.root/"delivery"
        export(read_sheet(self.one), directory)
        path = directory/"manifest.json"
        manifest = json.loads(path.read_text())
        manifest["spans"][0]["output"] = "../sound-check.wav"
        path.write_text(json.dumps(manifest))
        self.assertEqual(self.run_cli("rebuild",directory,self.root/"bad.wav")[0], 2)

    def test_invalid_inputs(self):
        prefix = 'FILE "sound-check.wav" WAVE\nTRACK 01 AUDIO\n'
        for body in ["INDEX 01 00:00:75", "INDEX 01 00:60:01", "INDEX 01 00:00:01",
                     "INDEX 01 00:00:00\nINDEX 01 00:00:01","INDEX 00 00:00:00",
                     "INDEX 01 00:00:00\nTRACK 03 AUDIO", "INDEX 01 00:00:00\nPOSTGAP 00:00:01",
                     "INDEX 01 00:00:00\nINDEX 02 00:00:01", "INDEX 01 99:59:74",
                     "INDEX 01 00:00:00\nFILE \"unused.wav\" WAVE", "BOGUS 0",
                     "INDEX 01 00:00:00\nTRACK 02 AUDIO\nINDEX 01 00:00:00"]:
            with self.subTest(body=body), self.assertRaises(Invalid):
                read_sheet(self.cue(prefix+body))
        for name in ["../sound-check.wav", "/dev/null", "C:\\test.wav"]:
            with self.assertRaisesRegex(Invalid, "relative"):
                read_sheet(self.cue(f'FILE "{name}" WAVE\nTRACK 01 AUDIO\nINDEX 01 00:00:00'))

    def test_bad_intermediate_frame_and_invalid_pcm(self):
        write(self.root/"side A.wav", bytes(50*S*4+4))
        with self.assertRaisesRegex(Invalid,"between CD sectors"):
            read_sheet(self.split)
        path = self.root/"side B.wav"
        orig = path.read_bytes()
        for data in [orig[:-1], orig[:22]+struct.pack("<H",1)+orig[24:], orig[:8]+b"xxxx"+orig[12:]]:
            path.write_bytes(data)
            with self.assertRaises(Invalid):
                inspect(path)

    def test_new_file_prefix_owned_by_preceding_index(self):
        text = self.split.read_text().replace("INDEX 01 00:00:00\n", "INDEX 01 00:00:00\n", 1)
        text = text[:text.rindex("00:00:00")]+"00:00:02"
        d = read_sheet(self.cue(text)).ledger
        self.assertEqual([(s["role"],s["frames"]) for s in d["spans"]],
                         [("program",40*S),("recorded-pregap",9*S),
                          ("recorded-pregap",2*S),("program",54*S+13)])

    def test_generated_partitions_random_between_files(self):
        rng = random.Random(1729)
        for run in range(24):
            t2, gap = rng.randint(2,9), rng.randint(1,4)
            final = t2 + gap + rng.randint(2,8)
            source = b"".join(struct.pack("<hh", i, -i) for i in range(final*S+7))
            write(self.root/"whole.wav",source)
            cuts = [0, t2*S, (t2+gap)*S, final*S+7]
            pieces = [(cuts[0],cuts[2]),(cuts[2],cuts[3])]
            for i,(a,b) in enumerate(pieces):
                write(self.root/f"part{i}.wav",source[4*a:4*b])
            sheet = self.cue(f'FILE part0.wav WAVE\nTRACK 01 AUDIO\nINDEX 01 00:00:00\nTRACK 02 AUDIO\nINDEX 00 00:00:{t2:02}\nFILE part1.wav WAVE\nINDEX 01 00:00:00')
            directory = self.root/f"d{run}"
            export(read_sheet(sheet, rng.choice(["previous","next","separate"])),directory)
            target = self.root/f"r{run}.wav"
            rebuild(directory,target)
            self.assertEqual(target.read_bytes(),(self.root/"whole.wav").read_bytes())


if __name__ == "__main__":
    unittest.main()
