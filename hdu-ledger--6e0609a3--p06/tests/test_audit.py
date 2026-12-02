import ctypes.util
import io
import os
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hdu_ledger import BLOCK, CHUNK, MASK, add_words, audit
from reference import Reference, card, hdu

SAMPLE = ROOT / "examples/night.fits"
RAW = SAMPLE.read_bytes()


def record(data):
    return audit(io.BytesIO(data))


def states(row):
    return row["datasum"]["status"], row["checksum"]["status"]


def flip(data, offset):
    return data[:offset] + bytes([data[offset] ^ 1]) + data[offset + 1:]


def replace_first_card(key, replacement, raw=RAW):
    position = raw.index(key.encode().ljust(8))
    return raw[:position] + replacement + raw[position + 80:]


class AuditTests(unittest.TestCase):
    def test_clean_and_boundaries(self):
        report = record(RAW)
        self.assertEqual("verified", report["status"])
        self.assertEqual(20160, report["bytes_read"])
        rows = report["hdus"]
        self.assertEqual([r["type"] for r in rows], ["PRIMARY", "BINTABLE", "TABLE"])
        self.assertEqual([r["data_bytes"] for r in rows], [6, 16, 10])
        self.assertEqual([r["header_start"] for r in rows], [0, 5760, 14400])
        self.assertEqual([r["data_start"] for r in rows], [2880, 11520, 17280])
        self.assertEqual([r["datasum"]["computed"] for r in rows], [983297, 66, 623180804])
        self.assertEqual([states(r) for r in rows], [("ok", "ok")] * 3)

    def test_damage_and_padding(self):
        for where, which, result, padding in [
            (411, 0, ("ok", "mismatch"), None),
            (2879, 0, ("ok", "mismatch"), "header_padding"),
            (11535, 1, ("mismatch", "mismatch"), None),
            (14399, 1, ("mismatch", "mismatch"), "data_padding"),
            (20159, 2, ("mismatch", "mismatch"), "data_padding")
        ]:
            with self.subTest(where=where):
                report = record(flip(RAW, where))
                self.assertEqual("failed", report["status"])
                for i, row in enumerate(report["hdus"]):
                    self.assertEqual(result if i == which else ("ok", "ok"), states(row))
                if padding:
                    problem, = report["hdus"][which]["issues"]
                    self.assertEqual((padding, where), (problem["code"], problem["offset"]))

    def test_independent_availability(self):
        no_hdu = replace_first_card("CHECKSUM", b" " * 80)
        report = record(no_hdu)
        self.assertEqual("unverified", report["status"])
        self.assertEqual(("ok", "absent"), states(report["hdus"][0]))
        self.assertEqual(("truncated", "absent"), states(record(no_hdu[:3000])["hdus"][0]))
        no_both = replace_first_card("DATASUM", b" " * 80, no_hdu)
        self.assertEqual(("absent", "absent"), states(record(no_both)["hdus"][0]))
        padded = replace_first_card("DATASUM", card("DATASUM", "' 00983297 '"))
        self.assertEqual(("ok", "mismatch"), states(record(padded)["hdus"][0]))
        for value, status in [("'  '", "undefined"), ("'4294967296'", "invalid"), ("'x'", "invalid")]:
            raw = replace_first_card("DATASUM", card("DATASUM", value))
            self.assertEqual(status, states(record(raw)["hdus"][0])[0])

    def test_eof_points(self):
        for cut, code in [(0, "truncated_header"), (32, "truncated_header"),
                          (2800, "truncated_header"), (2883, "truncated_data"),
                          (2890, "truncated_padding"), (8000, "truncated_header"),
                          (11531, "truncated_data"), (20159, "truncated_padding")]:
            report = record(RAW[:cut])
            row = report["hdus"][-1]
            self.assertEqual("failed", report["status"])
            self.assertEqual((code, cut), (row["issues"][-1]["code"], row["end_observed"]))
            self.assertNotIn("ok", states(row))
        self.assertEqual("invalid_header", record(RAW + b"x" * 80)["hdus"][-1]["issues"][0]["code"])

    def test_groups_heap_and_zero_axes(self):
        raw = hdu([("SIMPLE", "T"), ("BITPIX", "16"), ("NAXIS", "3"), ("NAXIS1", "0"),
                   ("NAXIS2", "4"), ("NAXIS3", "3"), ("GROUPS", "T"), ("PCOUNT", "2"),
                   ("GCOUNT", "11")], bytes(308))
        self.assertEqual(308, record(raw)["hdus"][0]["data_bytes"])
        raw = hdu([("SIMPLE", "T"), ("BITPIX", "8"), ("NAXIS", "0")], b"")
        ext = hdu([("XTENSION", "'BINTABLE'"), ("BITPIX", "8"), ("NAXIS", "2"),
                   ("NAXIS1", "8"), ("NAXIS2", "1"), ("PCOUNT", "3980"), ("GCOUNT", "1")],
                  bytes(3988))
        rows = record(raw + ext)["hdus"]
        self.assertEqual([(r["data_bytes"], r["end_expected"]) for r in rows], [(0, 2880), (3988, 11520)])

    def test_malformed_layout(self):
        for key, value in [("NAXIS", "1000"), ("NAXIS1", "-1"), ("BITPIX", "12")]:
            row = record(replace_first_card(key, card(key, value)))["hdus"][0]
            self.assertEqual("invalid", row["layout"])
            self.assertEqual(RAW.index(key.encode().ljust(8)), row["issues"][0]["offset"])

    def test_short_reads_without_seeking(self):
        class Pipe(io.BytesIO):
            def read(self, n=-1):
                if not 0 < n <= CHUNK:
                    raise AssertionError(n)
                return super().read(min(n, 17))

            def seek(self, *args):
                raise AssertionError("seek on a pipe")
        self.assertEqual(record(RAW), audit(Pipe(RAW)))

    def test_multichunk_and_carry(self):
        size = CHUNK * 2 + 1
        data = b"\xff" * size
        raw = hdu([("SIMPLE", "T"), ("BITPIX", "8"), ("NAXIS", "1"), ("NAXIS1", str(size))], data)
        row = record(raw)["hdus"][0]
        self.assertEqual(0xff000000, row["datasum"]["computed"])
        self.assertEqual(MASK, add_words(0, b"\xff" * BLOCK))
        self.assertEqual(1, add_words(MASK, struct.pack(">I", 1)))

    def test_cli_reports_closed_output(self):
        for flags in ([], ["--json"]):
            read_end, write_end = os.pipe()
            os.close(read_end)
            with os.fdopen(write_end, "wb") as dest:
                result = subprocess.run([sys.executable, str(ROOT / "hdu_ledger.py"),
                                         *flags, str(SAMPLE)], stdout=dest, stderr=subprocess.PIPE)
            self.assertEqual(2, result.returncode, result.stderr)

    def test_batch_reports_all_files_and_exit_priority(self):
        with tempfile.TemporaryDirectory() as temp:
            invalid = Path(temp) / "short.fits"
            invalid.write_bytes(RAW[:-1])
            missing = str(Path(temp) / "missing")
            args = [sys.executable, str(ROOT / "hdu_ledger.py"), "--json",
                    str(SAMPLE), missing, str(invalid)]
            result = subprocess.run(args, capture_output=True)
            report = json.loads(result.stdout)
            self.assertEqual(2, result.returncode)
            self.assertEqual(["verified", "io_error", "failed"], [x["status"] for x in report["files"]])
            self.assertEqual({"verified": 1, "io_error": 1, "failed": 1, "unverified": 0},
                             report["counts"])

    def test_cli_json_saved_and_reopened(self):
        cli = [sys.executable, "-B", str(ROOT / "hdu_ledger.py")]
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "report.json"
            with output.open("w") as stream:
                proc = subprocess.run(cli + ["--json", "-"], input=RAW, stdout=stream)
            self.assertEqual(0, proc.returncode)
            self.assertEqual(record(RAW), json.loads(output.read_text()))
            self.assertEqual(2, subprocess.run(cli + [str(Path(temp) / "missing")], capture_output=True).returncode)
        for raw, exit_code in [(RAW[:-1], 1), (replace_first_card("CHECKSUM", b" " * 80), 3)]:
            self.assertEqual(exit_code, subprocess.run(cli + ["-"], input=raw, capture_output=True).returncode)

    @unittest.skipUnless(ctypes.util.find_library("cfitsio"), "libcfitsio unavailable")
    def test_cfitsio_differential(self):
        ref = Reference()
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.fits"
            ref.sign(path)
            self.assertEqual(RAW, path.read_bytes())
            for raw in (RAW, flip(RAW, 411), flip(RAW, 11535), flip(RAW, 20159),
                        replace_first_card("CHECKSUM", b" " * 80)):
                path.write_bytes(raw)
                for row in record(raw)["hdus"]:
                    datasum, hdusum, data_ok, hdu_ok = ref.examine(path, row["index"] + 1)
                    self.assertEqual((datasum, hdusum), (row["datasum"]["computed"], row["checksum"]["computed"]))
                    reference = {-1: "mismatch", 0: "absent", 1: "ok"}
                    self.assertEqual((reference[data_ok], reference[hdu_ok]), states(row))


if __name__ == "__main__":
    unittest.main()
