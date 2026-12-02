import json
import subprocess
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATA = (ROOT / "examples/two-pulses.flac").read_bytes()
CUE = 46
SECOND = CUE + 396 + 36 + 24
OUT = SECOND + 36 + 36


def run(data):
    p = subprocess.run([sys.executable, str(ROOT / "cuesmith.py"), "--json", "-"],
                       input=data, capture_output=True)
    return p.returncode, json.loads(p.stdout)


def altered(pos, value):
    return DATA[:pos] + value + DATA[pos + len(value):]


class AuditTests(unittest.TestCase):
    def test_demo_exact(self):
        code, result = run(DATA)
        self.assertEqual(code, 0)
        point = result["sheets"][0]["tracks"][1]["indexes"][1]
        self.assertEqual((point["relative_sample"], point["stream_sample"], point["seconds"]),
                         (11760, 99960, "34/15"))

    def test_unknown_total(self):
        code, result = run(altered(21, bytes([DATA[21] & 0xf0]) + bytes(4)))
        self.assertEqual(code, 0)
        self.assertIsNone(result["streaminfo"]["total_samples"])

    def test_misaligned_index(self):
        code, result = run(altered(SECOND + 36 + 12, (11761).to_bytes(8, "big")))
        self.assertEqual(code, 1)
        self.assertIn("cd.index_alignment", [i["code"] for i in result["issues"]])

    def test_wrong_leadout(self):
        code, result = run(altered(OUT + 8, bytes([255])))
        self.assertEqual(code, 1)
        self.assertIn("cue.leadout_number", [i["code"] for i in result["issues"]])

    def test_bad_metadata(self):
        for data in (b"OggS", DATA[:120], altered(4, b"\x01"), altered(5, b"\0\0!")):
            with self.subTest(data=data[:8]):
                code, result = run(data)
                self.assertEqual(code, 1)
                self.assertEqual(result["status"], "invalid")

    def test_absent_native_block(self):
        end = CUE + int.from_bytes(DATA[43:46], "big")
        code, result = run(DATA[:42] + DATA[end:])
        self.assertEqual(code, 3)
        self.assertEqual(result["status"], "no_cuesheet")

    def test_bad_index_number(self):
        code, result = run(altered(SECOND + 36 + 12 + 8, b"\x04"))
        self.assertEqual(code, 1)
        self.assertIn("cue.index_number", [i["code"] for i in result["issues"]])

    def test_zero_rate_non_cd_audio_and_data(self):
        data = bytearray(DATA)
        data[18:20] = bytes(2)
        data[20] &= 15
        data[CUE+128:CUE+137] = bytes(9)
        data[OUT+8] = 255
        code, report = run(data)
        self.assertEqual(code, 1)
        self.assertIn("stream.audio_rate", [i["code"] for i in report["issues"]])
        for pos in (CUE + 396, SECOND):
            data[pos + 21] = 128
        code, report = run(data)
        self.assertEqual(code, 0)
        self.assertIsNone(report["sheets"][0]["tracks"][1]["indexes"][1]["seconds"])

    def test_reserved_error_byte(self):
        for pos, name in ((CUE+394, "cue.reserved"), (CUE+136, "cue.reserved"),
                          (SECOND+34, "cue.track_reserved"), (SECOND+21, "cue.track_reserved"),
                          (SECOND+36+11, "cue.index_reserved")):
            with self.subTest(pos=pos):
                code, result = run(altered(pos, bytes([DATA[pos] | 1])))
                self.assertEqual(code, 1)
                self.assertIn((name, pos), [(i["code"], i["byte"]) for i in result["issues"]])

    def test_csv_export_intervals(self):
        import csv
        import io
        cli = [sys.executable, str(ROOT / "cuesmith.py"), "--csv", "-"]
        p = subprocess.run(cli, input=DATA, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = list(csv.DictReader(io.StringIO(p.stdout.decode())))
        self.assertEqual(len(rows), 5)
        self.assertEqual([r["index"] for r in rows], ["00","01","00","01","02"])
        self.assertEqual([r["stop_sample"] for r in rows[:-1]], [r["start_sample"] for r in rows[1:]])
        self.assertEqual((rows[3]["duration_seconds"], rows[3]["cd_file_msf"]), ("4/15","00:02:20"))
        self.assertEqual(sum(int(r["length_samples"]) for r in rows), 176400)
        p = subprocess.run(cli, input=altered(OUT+8, b"\xff"), capture_output=True)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(p.stdout, b"")
        self.assertIn(b"cue.leadout_number", p.stderr)

    def test_general_sample_precision(self):
        import csv
        import io
        data = bytearray(DATA)
        data[CUE+128:CUE+137] = bytes(9)
        data[OUT+8] = 255
        data[SECOND+36+12:SECOND+36+20] = (1).to_bytes(8, "big")
        p = subprocess.run([sys.executable, str(ROOT / "cuesmith.py"), "--csv", "-"],
                           input=data, capture_output=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = list(csv.DictReader(io.StringIO(p.stdout.decode())))
        self.assertEqual(rows[3]["cd_file_msf"], "")
        self.assertEqual(rows[2]["duration_seconds"], "1/44100")
