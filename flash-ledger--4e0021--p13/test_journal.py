import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from journal import Geometry, Nor, Operation, plan, recover
from ledger import cuts, oracle

EXAMPLE = Path(__file__).resolve().parent / "examples/oven.json"
CLI = Path(__file__).resolve().parent / "ledger.py"


def append(media, text, adapter="commit-last"):
    for op in plan(media, text, adapter):
        media.apply(op)


class JournalTests(unittest.TestCase):
    def test_media_rules(self):
        g = Geometry(2, 2, 1, 4)
        media = Nor(g)
        media.apply(Operation("program", 0, bytes(4)), 2)
        self.assertEqual(media.data[:4], bytes.fromhex("0000ffff"))
        for bad in [Operation("write", 0, b"\xff" * 4),
                    Operation("write", 1, bytes(4)),
                    Operation("write", g.image_size, bytes(4)),
                    Operation("erase", 4, b"\xff" * g.sector_size),
                    Operation("erase", 0, bytes(4))]:
            with self.assertRaises(ValueError):
                media.apply(bad)
        media.apply(Operation("erase", 0, b"\xff" * g.sector_size), 1)
        self.assertEqual(media.data[:4], bytes.fromhex("ff00ffff"))

    def test_geometry_limits(self):
        for args in [(1, 2, 1, 4), (2, 0, 1, 4), (2, 2, 3, 4), (2, 2, 1, 3), (2, 2, True, 4)]:
            with self.assertRaises(ValueError):
                Geometry(*args)

    def test_cuts_across_geometries_wrap_and_payloads(self):
        events = ["", "same", "same", "炉温", "x" * 18, "a,b", "🌡", "last", "9", "10"]
        for g in (Geometry(2, 1, 1, 1), Geometry(2, 3, 2, 2), Geometry(3, 2, 2, 8),
                  Geometry(2, 4, 1, 16), Geometry(3, 3, 3, 4)):
            media = Nor(g)
            with self.subTest(g=g):
                for idx in range(1, len(events) + 1):
                    rows = [c.row for c in cuts(media, events, idx, "commit-last")]
                    self.assertTrue(all(r["ok"] for r in rows))
                    self.assertEqual(rows[-1]["operation"], "ack")
                    self.assertEqual(recover(media), oracle(events, idx, g.retain))

    def test_reboot_after_torn_frame_allows_different_payload(self):
        g = Geometry(2, 3, 2, 4)
        media = Nor(g)
        append(media, "old")
        media.apply(plan(media, "lost")[0], 1)
        reboot = Nor(g, bytes(media.data))
        self.assertEqual(recover(reboot), [(1, "old")])
        append(reboot, "replacement")
        self.assertEqual(recover(Nor(g, reboot.data)), [(1, "old"), (2, "replacement")])

    def test_interrupted_rotation_can_restart(self):
        g = Geometry(2, 2, 2, 4)
        media = Nor(g)
        for text in ("A", "B", "C"):
            append(media, text)
        for cut in cuts(media, list("ABCD"), 4, "commit-last"):
            reboot = Nor(g, cut.image)
            prior = recover(reboot)
            append(reboot, "new")
            self.assertEqual(recover(reboot), [prior[-1], (prior[-1][0] + 1, "new")])

    def test_mutation_at_sector_publication(self):
        g = Geometry(2, 3, 2, 4)
        media = Nor(g)
        for text in ("a", "b", "c"):
            append(media, text, "publish-first")
        first = next(c for c in cuts(media, list("abcd"), 4, "publish-first") if not c.row["ok"])
        self.assertEqual((first.row["cut"], first.row["operation"], first.row["observed"]),
                         (20, "publish", []))

    def test_cli_replay_matches_csv_and_raw_image(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "matrix.csv"
            img = Path(temp) / "cut.bin"

            def cli(*args):
                return subprocess.run([sys.executable, CLI, *args], text=True, capture_output=True)

            sweep = cli("sweep", EXAMPLE, "--output", out, "--adapter", "publish-first")
            self.assertEqual(sweep.returncode, 1)
            first = json.loads(sweep.stdout)["first_failure"]
            with out.open() as handle:
                rows = list(csv.DictReader(handle))
            failing = next(row for row in rows if row["ok"] == "False")
            self.assertEqual(json.loads(failing["before"]), first["before"])
            replay = cli("replay", EXAMPLE, "--adapter", "publish-first", "--append",
                         str(first["append"]), "--cut", str(first["cut"]), "--image", img)
            self.assertEqual(replay.returncode, 1)
            expected = json.loads(replay.stdout)["observed"]
            result = cli("recover", EXAMPLE, img)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["records"], expected)
            for invalid in (("recover", EXAMPLE, out),
                            ("replay", EXAMPLE, "--append", "1", "--cut", "12345"),
                            ("sweep", EXAMPLE, "--output", EXAMPLE)):
                self.assertEqual(cli(*invalid).returncode, 2)

    def test_export_preserves_input_alias_and_prior_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            trace = root / "input.json"
            trace.write_bytes(EXAMPLE.read_bytes())
            alias = root / "alias.bin"
            alias.hardlink_to(trace)
            for command in (("replay", "--append", "1", "--cut", "0", "--image"),
                            ("sweep", "--output")):
                result = subprocess.run([sys.executable, CLI, command[0], trace,
                                         *command[1:], alias], capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(trace.read_bytes(), EXAMPLE.read_bytes())
                self.assertTrue(trace.samefile(alias))
            image = root / "prior.bin"
            image.write_bytes(b"previously exported image")
            invalid = subprocess.run([sys.executable, CLI, "replay", trace, "--append", "1",
                                      "--cut", "10000", "--image", image], capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertEqual(image.read_bytes(), b"previously exported image")

    def test_payload_validation(self):
        g = Geometry(2, 2, 1, 4)
        for invalid in (None, "é" * 10):
            with self.assertRaises(ValueError):
                plan(Nor(g), invalid)


if __name__ == "__main__":
    unittest.main()
