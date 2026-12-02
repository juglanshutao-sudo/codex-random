import csv
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import ledger


def form(*chunks):
    body = b"WAVE" + b"".join(t + struct.pack("<I", len(b)) + b + bytes(len(b) % 2) for t, b in chunks)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def make_bext(ref=b"LAB-042", history=b"A=PCM\r\n"):
    header = bytearray(602)
    header[288:320] = ref.ljust(32, b"\x00")
    struct.pack_into("<QH", header, 338, (6 << 32) + 17, 2)
    struct.pack_into("<5h", header, 412, -2300, 50, -100, -2000, 32767)
    return bytes(header) + history


PCM8 = struct.pack("<HHIIHH", 1, 1, 8000, 8000, 1, 8)
SOURCE = ROOT / "examples" / "pier" / "deposit"
DELIVERY = ROOT / "examples" / "pier" / "delivery"
CATALOG = ROOT / "examples" / "pier.csv"


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def run_cli(self, *args, code):
        r = subprocess.run([sys.executable, ROOT / "ledger.py", *args], capture_output=True)
        self.assertEqual(r.returncode, code, r.stderr)
        return r

    def sample(self, *chunks):
        f = self.base / "test.wav"
        f.write_bytes(form(*chunks))
        return f

    def test_checked_in_demo(self):
        report = json.loads(self.run_cli("audit", CATALOG, DELIVERY, code=1).stdout)
        self.assertEqual(report, json.loads((ROOT / "examples/receipt.json").read_text()))
        rows = {row["reference"]: row for row in report["assets"]}
        self.assertEqual(rows["REEL-001"]["findings"], ["renamed"])
        self.assertEqual(set(rows["REEL-002"]["differences"]), {"description"})
        self.assertEqual(set(rows["REEL-003"]["differences"]), {"pcm_sha256"})
        self.assertEqual(len(rows["REEL-004"]["observed_paths"]), 2)
        self.assertEqual(rows["REEL-005"]["findings"], ["missing"])
        self.assertEqual(rows["REEL-TEST"]["findings"], ["unexpected"])

    def test_snapshot_reopens_and_wave_library_agrees(self):
        baseline = self.base / "manifest.csv"
        baseline.write_bytes(self.run_cli("snapshot", SOURCE, code=0).stdout)
        with baseline.open(newline="") as f:
            for row in csv.DictReader(f):
                with wave.open(str(SOURCE / row["path"])) as stream:
                    self.assertEqual(int(row["sample_rate"]), stream.getframerate())
                    digest = hashlib.sha256(stream.readframes(stream.getnframes())).hexdigest()
                self.assertEqual(row["pcm_sha256"], digest)
        self.assertEqual(json.loads(self.run_cli("audit", baseline, SOURCE, code=0).stdout)["finding_counts"],
                         {"verified": 5})

    def test_odd_pad_large_payload_unaligned_chunk_and_history(self):
        payload = bytes(range(251)) * 4201
        stream = self.sample((b"JUNK", b"abc"), (b"data", payload), (b"fmt ", PCM8), (b"bext", make_bext()))
        row = ledger.inspect(stream)
        self.assertEqual(row["pcm_sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(row["time_reference"], str((6 << 32) + 17))
        self.assertEqual(row["loudness_raw"], "-2300,50,-100,-2000,32767")
        self.assertEqual(row["coding_history"], "A=PCM\r\n")
        self.assertEqual(row["pcm_bytes"], str(len(payload)))

    def test_format_changes_with_identical_payload(self):
        chunks = [(b"bext", make_bext()), (b"fmt ", PCM8), (b"data", b"abc")]
        self.sample(*chunks)
        baseline = self.base / "manifest.csv"
        baseline.write_bytes(self.run_cli("snapshot", self.base, code=0).stdout)
        chunks[1] = (b"fmt ", struct.pack("<HHIIHH", 1, 1, 16000, 16000, 1, 8))
        self.sample(*chunks)
        report = json.loads(self.run_cli("audit", baseline, self.base, code=1).stdout)
        self.assertEqual(report["finding_counts"], {"format_changed": 1})
        self.assertEqual(set(report["assets"][0]["differences"]), {"sample_rate"})

    def test_duplicate_references_on_catalog_side(self):
        rows = ledger.catalog(CATALOG)
        rows[0][ledger.IDENTITY] = rows[1][ledger.IDENTITY]
        actual, errors = ledger.scan(SOURCE)
        report = ledger.compare(rows, actual, errors)
        duplicate = next(x for x in report["assets"] if x["findings"] == ["duplicate_reference"])
        self.assertEqual(len(duplicate["catalog_paths"]), 2)
        self.assertNotIn("differences", duplicate)

    def test_bad_file_baseline_all_or_nothing_and_audit_evidence(self):
        shutil.copy(SOURCE / "bell.wav", self.base)
        path = self.base / "broken.wav"
        path.write_bytes(b"RIFF")
        snap = self.run_cli("snapshot", self.base, code=2)
        self.assertEqual(snap.stdout, b"")
        self.assertIn(b"broken.wav", snap.stderr)
        report = json.loads(self.run_cli("audit", CATALOG, self.base, code=2).stdout)
        self.assertEqual(report["read_errors"][0]["path"], "broken.wav")
        self.assertEqual(report["finding_counts"]["verified"], 1)
        path.unlink()
        self.assertTrue(self.run_cli("snapshot", self.base, code=0).stdout)

    def test_unreadable_expected_and_renamed_paths_are_unverified(self):
        (self.base / "gate.wav").write_bytes(b"bad")
        report = json.loads(self.run_cli("audit", CATALOG, self.base, code=2).stdout)
        by_id = {asset["reference"]: asset for asset in report["assets"]}
        self.assertEqual(report["finding_counts"], {"unverified": 5})
        self.assertEqual(by_id["REEL-002"]["uncertainty"]["path"], "gate.wav")
        self.assertEqual(by_id["REEL-001"]["uncertainty"]["basis"], "possible_unidentified_rename")
        self.assertEqual(report["unresolved_candidates"], report["read_errors"])
        (self.base / "gate.wav").unlink()
        clean = json.loads(self.run_cli("audit", CATALOG, self.base, code=1).stdout)
        self.assertEqual(clean["finding_counts"], {"missing": 5})

    def test_unidentified_readable_can_also_be_renamed(self):
        self.sample((b"fmt ", PCM8), (b"data", b"a"), (b"bext", make_bext(ref=b"")))
        report = json.loads(self.run_cli("audit", CATALOG, self.base, code=1).stdout)
        self.assertEqual(report["finding_counts"], {"unidentified": 1, "unverified": 5})
        self.assertEqual(report["unresolved_candidates"][0]["path"], "test.wav")

    def test_extensible_pcm(self):
        fmt = struct.pack("<HHIIHHHHI", 65534, 2, 48000, 288000, 6, 24, 22, 20, 3) + ledger.PCM_GUID
        p = self.sample((b"fmt ", fmt), (b"data", bytes(12)), (b"bext", make_bext()))
        row = ledger.inspect(p)
        self.assertEqual((row["valid_bits"], row["channel_mask"]), ("20", "3"))
        p = self.sample((b"fmt ", fmt), (b"data", bytes(11)), (b"bext", make_bext()))
        with self.assertRaisesRegex(ledger.Problem, "incomplete final"):
            ledger.inspect(p)

    def test_ambiguity_prevents_baseline(self):
        self.sample((b"fmt ", PCM8), (b"data", b"\0"), (b"bext", make_bext(ref=b" ")))
        self.assertIn(b"empty originator reference", self.run_cli("snapshot", self.base, code=2).stderr)
        shutil.copy(SOURCE / "gate.wav", self.base / "test.wav")
        shutil.copy(SOURCE / "gate.wav", self.base / "renamed.bwf")
        self.assertIn(b"duplicate reference", self.run_cli("snapshot", self.base, code=2).stderr)

    def test_invalid_chunks_rejected(self):
        for chunks, message in [
            ([(b"bext", make_bext()), (b"fmt ", PCM8)], "missing"),
            ([(b"bext", make_bext()), (b"fmt ", PCM8), (b"data", b""), (b"data", b"")], "duplicate"),
            ([(b"bext", b"short"), (b"fmt ", PCM8), (b"data", b"")], "length"),
            ([(b"bext", make_bext()), (b"fmt ", b"\x03\x00" + PCM8[2:]), (b"data", b"")], "format tag")
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ledger.Problem, message):
                ledger.inspect(self.sample(*chunks))

    def test_header_and_size_mismatch(self):
        p = self.sample((b"fmt ", PCM8))
        p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaisesRegex(ledger.Problem, "file size"):
            ledger.inspect(p)

    def test_bad_catalog(self):
        path = self.base / "bad.csv"
        path.write_text("originator_reference,originator_reference\na,a\n")
        self.assertIn(b"columns", self.run_cli("audit", path, SOURCE, code=2).stderr)
        rows = ledger.catalog(CATALOG)
        rows[1]["path"] = rows[0]["path"]
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, ledger.COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        self.assertIn(b"duplicate catalog path", self.run_cli("audit", path, SOURCE, code=2).stderr)


if __name__ == "__main__":
    unittest.main()
