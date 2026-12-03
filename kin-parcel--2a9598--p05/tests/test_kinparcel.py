import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import gedkin
import kinparcel


HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE / "examples/lantern-island.ged"
RAW = SOURCE.read_bytes()
OPT = ["--seed", "@LANTERN@", "--direction", "descendants", "--generations", "3", "--private", "@POCKET@"]


def call(*args):
    return subprocess.run([sys.executable, str(HERE/"kinparcel.py"), *map(str, args)], capture_output=True)


def selection(raw=RAW, seeds=("@LANTERN@",), private=("@POCKET@",), direction="descendants", depth=3):
    tree = gedkin.model(gedkin.parse(raw))
    return gedkin.render(tree, seeds, private, direction, depth, hashlib.sha256(raw).hexdigest())


class Selection(unittest.TestCase):
    def test_private_barrier_and_fields(self):
        public, ledger = selection()
        self.assertEqual([r["original"] for r in ledger["included"]], ["@LANTERN@", "@DRIFT@", "@LEAF@"])
        for marker in ["POCKET", "信标蜗牛", "青石秘密码头", "family-private", "幽礁", "霁珠", "NOTE", "DATE", "OBJE"]:
            self.assertNotIn(marker, public.decode())
        self.assertIn("2 PEDI ADOPTED", public.decode())
        self.assertEqual(gedkin.verify(public)["membership_edges"], 4)

    def test_depth_multi_seed_and_directions(self):
        for depth, expected in [(0, 1), (1, 3), (2, 5)]:
            data, _ = selection(seeds=["@LEAF@"], direction="ancestors", depth=depth)
            self.assertEqual(gedkin.verify(data)["people"], expected)
        data, ledger = selection(seeds=["@LEAF@", "@DRIFT@"], direction="ancestors", depth=1)
        self.assertEqual(gedkin.verify(data)["families"], 2)
        self.assertEqual({r["generation"] for r in ledger["included"]}, {0, 1})

    def test_unknown_seeds_and_privacy(self):
        for seeds, private in [(["@TYPO@"], []), (["@LANTERN@"], ["@TYPO@"]), (["@SEALED@"], []), (["@DRIFT@"], ["@DRIFT@"])]:
            with self.assertRaises(gedkin.ParcelError):
                selection(seeds=seeds, private=private)

    def test_restricted_family_blocks_traversal(self):
        data, _ = selection(RAW.replace(b"0 @QUAY@ FAM", b"0 @QUAY@ FAM\n1 RESN LOCKED"))
        self.assertEqual(gedkin.verify(data)["people"], 1)

    def test_unknown_and_uncertain_children(self):
        raw = RAW.replace(b"2 STAT PROVEN", b"2 STAT CHALLENGED").replace(b"1 CHIL @DRIFT@", b"1 CHIL @VOID@")
        data, ledger = selection(raw)
        self.assertEqual(gedkin.verify(data)["people"], 1)
        self.assertEqual(ledger["omitted"]["uncertain_links"], 1)
        self.assertEqual(ledger["omitted"]["void_pointers"], 1)

    def test_corrupt_graph(self):
        for old, new in [(b"1 FAMS @QUAY@", b"1 FAMS @ABSENT@"), (b"1 HUSB @LANTERN@", b"1 HUSB @MISSING@"),
                         (b"1 FAMS @QUAY@", b"1 FAMC @QUAY@"), (b"1 CHIL @DRIFT@", b"1 CHIL @DRIFT@\n1 CHIL @DRIFT@"),
                         (b"0 @TIDE@ INDI", b"0 @LANTERN@ INDI"), (b"2 VERS 7.0", b"2 VERS 5.5.1"),
                         (b"2 PEDI ADOPTED", b"3 PEDI ADOPTED")]:
            with self.subTest(old=old), self.assertRaises(gedkin.ParcelError):
                selection(RAW.replace(old,new,1))

    def test_truncated_or_injected_share(self):
        public, _ = selection()
        for new in [public[:-8], public.replace(b"0 TRLR", b"0 @O1@ OBJE\n1 FILE private.jpg\n0 TRLR"),
                    public.replace(b"1 FAMS @F1@", b"1 FAMS @F1@\n2 NOTE hidden")]:
            with self.assertRaises(gedkin.ParcelError):
                gedkin.verify(new)

    def test_line_endings_and_stripped_fields(self):
        raw = b"\xef\xbb\xbf" + RAW.replace(b"\n", b"\r\n")
        self.assertEqual(selection(raw)[0], selection()[0])
        data, _ = selection(RAW.replace("1 NAME 雾灯 /榆/".encode(), b"1 NAME SECRET\n2 RESN PRIVACY"))
        self.assertIn(b"1 NAME Unnamed", data)
        self.assertNotIn(b"SECRET", data)


class Publication(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.out = root / "share/tree.ged"
        self.audit = root / "local/audit.json"

    def tearDown(self):
        self.tmp.cleanup()

    def export(self):
        return call("export", SOURCE, *OPT, "--out", self.out, "--audit", self.audit)

    def test_export_reopen_and_reexport(self):
        self.assertEqual(self.export().returncode, 0)
        self.assertEqual(self.audit.stat().st_mode & 0o777, 0o600)
        self.assertEqual([p.name for p in self.out.parent.iterdir()], ["tree.ged"])
        check = call("verify", self.out, "--audit", self.audit)
        self.assertTrue(json.loads(check.stdout)["audit_digest_matches"])
        self.assertEqual(self.export().returncode, 0)
        second = call("preview", self.out, "--seed", "@I3@", "--direction", "ancestors", "--generations", "5")
        self.assertEqual(json.loads(second.stdout)["reopen"]["people"], 3)

    def test_interrupted_after_audit_recovers(self):
        data, ledger = selection()
        original = kinparcel.publish
        def stop_at_share(path, contents, private=False):
            if not private:
                raise OSError("simulated storage failure")
            original(path, contents, private)
        with patch("kinparcel.publish", side_effect=stop_at_share):
            with self.assertRaises(OSError):
                kinparcel.save_pair(SOURCE, self.out, self.audit, data, gedkin.json_bytes(ledger))
        self.assertTrue(self.audit.exists())
        self.assertFalse(self.out.exists())
        original_audit = self.audit.read_bytes()
        self.assertEqual(self.export().returncode, 0)
        self.assertEqual(self.audit.read_bytes(), original_audit)

    def test_collisions_and_directory_isolation(self):
        self.out.parent.mkdir()
        self.out.write_text("keep")
        self.assertEqual(self.export().returncode, 2)
        self.assertEqual(self.out.read_text(), "keep")
        self.assertFalse(self.audit.exists())
        self.out.unlink()
        self.audit = self.out.parent / "nested/ledger.json"
        self.assertEqual(self.export().returncode, 2)
        self.assertFalse(self.out.exists())

    def test_name_mask_preflight_and_roundtrip(self):
        options = [*OPT, "--mask-name", "@DRIFT@"]
        preview = json.loads(call("preview", SOURCE, *options).stdout)
        self.assertEqual(preview["selected"][1]["name"], "Person I2")
        self.assertEqual(preview["recipient_families"][0]["members"][1],
                         {"id": "@I2@", "role": "CHIL", "qualifiers": {"PEDI": "ADOPTED", "STAT": "PROVEN"}})
        result = call("export", SOURCE, *options, "--out", self.out, "--audit", self.audit)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("浮简", self.out.read_text())
        self.assertNotIn("MASK", self.out.read_text())
        self.assertNotIn("@DRIFT@", self.out.read_text())
        ledger = json.loads(self.audit.read_bytes())
        self.assertEqual(ledger["mask_names"], ["@DRIFT@"])
        self.assertEqual(gedkin.verify(self.out.read_bytes())["membership_edges"], 4)
        wrong = call("preview", SOURCE, *OPT, "--mask-name", "@TYPO@")
        self.assertEqual(wrong.returncode, 2)

    def test_digest_and_link_rejection(self):
        self.assertEqual(self.export().returncode, 0)
        self.out.write_bytes(self.out.read_bytes().replace(b"Unnamed", b"Anonymous") + b"\r")
        self.assertEqual(call("verify", self.out, "--audit", self.audit).returncode, 2)
        self.out.unlink()
        self.out.symlink_to(SOURCE)
        self.assertEqual(self.export().returncode, 2)


if __name__ == "__main__":
    unittest.main()
