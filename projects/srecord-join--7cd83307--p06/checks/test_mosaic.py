import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mosaic as m

ROOT = Path(m.__file__).resolve().parent


class MergeChecks(unittest.TestCase):
    def test_independent_fixed_vectors(self):
        for line, expected in [
            (b"S10500000102F7", (1, 0, b"\x01\x02")),
            (b"S205010000AB4E", (2, 0x10000, b"\xab")),
            (b"S306FFFFFFFFAA53", (3, 0xFFFFFFFF, b"\xaa")),
            (b"S5030002FA", (5, 2, b"")),
            (b"S604000001FA", (6, 1, b"")),
            (b"S70500000000FA", (7, 0, b"")),
            (b"S804000000FB", (8, 0, b"")),
            (b"S9030000FC", (9, 0, b"")),
        ]:
            self.assertEqual(m.decode(line), expected)
            self.assertEqual(m.record(*expected), line.decode())

    def test_format_rejections(self):
        invalid = ["S401FF", "S1", "S1031000F", "S10300FF", "S103000000",
                   "S105ffff0001fb", "S104FFFF00FF", "S10400 001AA",
                   m.record(1, 0xffff, b"\x00\x01"), m.record(9, 0, b"x")]
        for line in invalid:
            with self.subTest(line=line), self.assertRaises(m.Invalid):
                m.decode(line.encode())

    def test_source_state_rejections(self):
        byte = m.record(1, 0, b"x")
        for lines in ([m.record(9, 0)], [byte, m.record(5, 2)],
                      [byte, m.record(6, 1), byte], [byte, m.record(5, 1), m.record(5, 1)],
                      [byte, m.record(8, 0)], [byte, m.record(0, 0, b"late")],
                      [m.record(0, 1, b"x"), byte], [byte, m.record(9, 0), byte]):
            with self.subTest(lines=lines), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "bad"
                path.write_text("\n".join(lines))
                with self.assertRaisesRegex(m.Invalid, str(path)):
                    m.read_source(path, 1)

    def test_sweep_against_dense_small_oracle(self):
        randomizer = random.Random(20261201)
        for _ in range(300):
            blocks = []
            by_address = {}
            for i in range(randomizer.randrange(1, 22)):
                start = randomizer.randrange(32)
                data = bytes(randomizer.randrange(4) for _ in range(randomizer.randrange(1, 11)))
                blocks.append(m.Block(start, data, 1, i + 1))
                for address, byte in enumerate(data, start):
                    by_address.setdefault(address, []).append((i + 1, byte))
            regions, identical, conflicts = m.join(blocks)
            got = {address: byte for start, data in regions for address, byte in enumerate(data, start)}
            self.assertEqual(got, {k: v[0][1] for k, v in by_address.items()})
            expected_bad = {k: v for k, v in by_address.items() if len({b for _, b in v}) > 1}
            self.assertEqual(identical, sum(len(v) > 1 for v in by_address.values()) - len(expected_bad))
            witness = {}
            for conflict in conflicts:
                for j in range(conflict["bytes"]):
                    witness[int(conflict["start"], 16) + j] = [
                        (w["line"], bytes.fromhex(w["hex"])[j]) for w in conflict["witnesses"]]
            self.assertEqual(witness, expected_bad)

    def test_canonical_and_cli_failure_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, audit = Path(tmp) / "result", Path(tmp) / "audit"
            def invoke(*args):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    return m.main([str(x) for x in args])
            a, b, c = [ROOT / "examples" / name for name in ["loader.s19","app.s19","patch-conflict.s19"]]
            self.assertEqual(invoke(a, b, "-o", out, "--report", audit), 0)
            expected = (ROOT / "evidence/joined.s19").read_bytes()
            self.assertEqual(out.read_bytes(), expected)
            self.assertEqual(json.loads(audit.read_text())["output_sha256"], hashlib.sha256(expected).hexdigest())
            self.assertEqual(invoke(b, a, "-o", out), 0)
            self.assertEqual(out.read_bytes(), expected)
            self.assertEqual(invoke(a, b, c, "-o", out, "--report", audit), 1)
            self.assertEqual(out.read_bytes(), expected)
            report = json.loads(audit.read_text())
            self.assertEqual([len(row["witnesses"]) for row in report["conflicts"]], [2, 3])
            self.assertEqual(invoke(a, "--report", out, "-o", out), 2)
            alias = Path(tmp) / "hardlink"
            os.link(out, alias)
            self.assertEqual(invoke(out, "-o", alias), 2)
            bad = Path(tmp) / "bad"
            bad.write_text("S10500000102FF\n")
            earlier = audit.read_bytes()
            self.assertEqual(invoke(a, bad, "-o", out, "--report", audit), 2)
            self.assertEqual(audit.read_bytes(), earlier)
            self.assertEqual(out.read_bytes(), expected)

    def test_entries_and_extremes(self):
        a = ROOT / "examples/loader.s19"
        high = ROOT / "examples/upper.s37"
        regs, _, report = m.analyze([a, high], None)
        self.assertTrue(report["entry_conflict"])
        self.assertEqual(report["ranges"][-1]["end_exclusive"], "0x100000000")
        regs, entry, report = m.analyze([a, high], 0x1000)
        self.assertEqual(report["status"], "clean")
        self.assertIn(b"S70500001000EA", m.export(regs, entry, 32, "auto"))
        with self.assertRaises(m.Invalid):
            m.export(regs, entry, 32, "24")
        lower = ROOT / "examples/no-entry.s28"
        regs, entry, report = m.analyze([lower], None)
        self.assertIsNone(entry)
        image = m.export(regs, entry, 3, "auto")
        self.assertEqual([line[:2] for line in image.splitlines()], [b"S0", b"S2", b"S2", b"S5"])

    def test_count_transition_and_payload_limits(self):
        for size, wanted in [(65535,b"S5"), (65536,b"S6")]:
            data = m.export([(0, bytes(size))], None, 1, "auto")
            last = data.splitlines()[-1]
            self.assertEqual(last[:2], wanted)
            self.assertEqual(m.decode(last)[1], size)
        for bits, maximum in [("16",252),("24",251),("32",250)]:
            image = m.export([(0, bytes(maximum))], 0, maximum, bits)
            self.assertEqual(len(m.decode(image.splitlines()[1])[2]), maximum)
            with self.assertRaises(m.Invalid):
                m.export([(0, b"x")], 0, maximum+1, bits)

    def test_two_destination_staging_and_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = ROOT / "examples/loader.s19"
            previous = base / "existing"
            previous.write_bytes(b"previous export")
            missing = base / "missing" / "new"
            cases = [
                ["--report", previous, "-o", missing],
                ["--report", missing, "-o", previous],
                ["--record-bytes", "0", "--report", previous],
                ["--width", "32", "--report", previous],
            ]
            for options in cases:
                proc = subprocess.run([sys.executable, str(ROOT / "mosaic.py"), source, *options],
                                      capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(previous.read_bytes(), b"previous export")
                self.assertEqual(list(base.glob(".mosaic-*")), [])

    def test_comparison_detects_holes_edits_and_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            before, after, audit = base / "before", base / "after", base / "report"
            expected = [(0, b"01234"), (10, b"ab"), (0xffffffff, b"x")]
            actual = [(2, b"2!4"), (8, b"12Ab"), (0xffffffff, b"x")]
            def write(path, regions, entry, chunk):
                path.write_bytes(m.export(regions, entry, chunk, "32"))
            def check():
                proc = subprocess.run([sys.executable, str(ROOT / "mosaic.py"), before,
                                       "--compare", after, "--report", audit], capture_output=True)
                return proc.returncode, json.loads(audit.read_text())["comparison"]
            write(before, expected, 0, 32)
            write(after, actual, 1, 2)
            code, match = check()
            self.assertEqual(code, 1)
            self.assertFalse(match["entry_match"])
            self.assertEqual([(row["kind"], int(row["start"], 16), row["bytes"]) for row in match["differences"]],
                             [("missing", 0, 2), ("changed", 3, 1), ("extra", 8, 2), ("changed", 10, 1)])
            self.assertEqual(match["differing_bytes"], 6)
            write(after, expected, None, 1)
            code, match = check()
            self.assertEqual((code, match["differing_bytes"], match["entry_match"]), (1, 0, False))
            write(after, expected, 0, 1)
            self.assertEqual(check()[0], 0)
            self.assertNotEqual(before.read_bytes(), after.read_bytes())

    def test_module_as_script(self):
        done = subprocess.run([sys.executable, str(ROOT / "mosaic.py"), str(ROOT / "examples/loader.s19")],
                              capture_output=True)
        self.assertEqual(done.returncode, 0)
        self.assertIn(b"8 mapped bytes", done.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
