import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from gedkin import ParcelError, json_bytes, model, parse, render
from review import explain, load_ledger, replay
from test_kinparcel import RAW, SOURCE, OPT, HERE, call


def artifacts(raw=RAW, generations=3):
    roots = parse(raw)
    tree = model(roots)
    public, ledger = render(tree, ["@LANTERN@"], ["@POCKET@"], "descendants",
                            generations, hashlib.sha256(raw).hexdigest(), ["@DRIFT@"])
    return public, ledger, explain(roots, tree, public, ledger)


class ReplayTests(unittest.TestCase):
    def test_reason_attribution_and_recipient_allowed_fields(self):
        public, ledger, report = artifacts(generations=1)
        people = {row["person"]: row["reason"] for row in report["people"]}
        self.assertEqual(people["@LEAF@"], "generation_limit")
        self.assertEqual(people["@MIST@"], "privacy_barrier")
        self.assertEqual(people["@TIDE@"], "no_directional_path")
        self.assertEqual(people["@SEALED@"], "restricted_person")
        self.assertEqual(people["@POCKET@"], "explicit_private")
        self.assertEqual(report["omitted_path_counts"]["OBJE.FILE"], 1)
        self.assertEqual(report["public_path_counts"]["INDI.FAMC.PEDI"], 1)
        self.assertNotIn("青石", str(report))
        self.assertNotIn("@POCKET@", public.decode())
        replayed = replay(RAW, public, ledger)
        self.assertEqual(replayed["private_review"], report)

    def test_alternate_route_and_restricted_edges(self):
        alt = RAW.replace(b"0 @MIST@ INDI\n", b"0 @MIST@ INDI\n1 FAMC @REED@\n")
        alt = alt.replace(b"1 CHIL @LEAF@", b"1 CHIL @LEAF@\n1 CHIL @MIST@")
        _, _, report = artifacts(alt)
        people = {row["person"]: row["reason"] for row in report["people"]}
        self.assertEqual(people["@MIST@"], "included")
        changed = alt.replace(b"1 FAMC @REED@\n1 NAME", b"1 FAMC @REED@\n2 RESN PRIVACY\n1 NAME")
        changed = changed.replace(b"2 STAT PROVEN", b"2 STAT CHALLENGED")
        changed = changed.replace(b"0 @VEIL@ FAM", b"0 @VEIL@ FAM\n1 RESN PRIVACY")
        _, _, report = artifacts(changed)
        edges = {(f["family"], m["person"]): m["reason"] for f in report["families"] for m in f["members"]}
        self.assertEqual(edges["@VEIL@", "@MIST@"], "restricted_family")
        self.assertEqual(edges["@REED@", "@MIST@"], "restricted_link")
        self.assertEqual(edges["@QUAY@", "@DRIFT@"], "uncertain_link")

    def test_replay_rejects_modified_source_mapping_and_valid_share(self):
        public, ledger, _ = artifacts()
        with self.assertRaisesRegex(ParcelError, "源家谱"):
            replay(RAW.replace(b"HEAD", b"head", 1), public, ledger)
        with self.assertRaisesRegex(ParcelError, "交付字节"):
            replay(RAW, public.replace(b"Person I2", b"Person I7"), ledger)
        ledger["included"][0]["generation"] = False
        with self.assertRaisesRegex(ParcelError, "重建的审计"):
            replay(RAW, public, ledger)

    def test_v1_compatibility_and_bad_audit_inputs(self):
        sample = HERE / "evidence/sample"
        args = ["replay", SOURCE, "--share", sample/"share/tree.ged", "--audit"]
        result = call(*args, sample/"private/audit.json")
        self.assertTrue(json.loads(result.stdout)["audit_replayed"])
        with self.assertRaisesRegex(ParcelError, "重复"):
            load_ledger(b'{"seed": [], "seed": []}')
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"private.json"
            ledger = json.loads((sample/"private/audit.json").read_bytes())
            for key, bad in [("seed", []), ("direction", {}), ("explicit_private", [[]]),
                             ("generations", True), ("profile", "unknown")]:
                p.write_bytes(json_bytes(dict(ledger, **{key: bad})))
                result = call(*args, p)
                self.assertEqual(result.returncode, 2, key)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_explain_preview_equals_completed_replay_and_no_public_audit(self):
        with tempfile.TemporaryDirectory() as temp:
            out, audit = Path(temp)/"share/family.ged", Path(temp)/"local/audit.json"
            options = [*OPT, "--mask-name", "@DRIFT@"]
            preview = json.loads(call("preview", SOURCE, *options, "--explain").stdout)
            self.assertEqual(call("export", SOURCE, *options, "--out", out, "--audit", audit).returncode, 0)
            repeat = json.loads(call("replay", SOURCE, "--share", out, "--audit", audit).stdout)
            self.assertEqual(preview["private_review"], repeat["private_review"])
            self.assertEqual(preview["reopen"], repeat["reopen"])
            self.assertEqual(list(out.parent.iterdir()), [out])
            for fragment in ("@LANTERN@", "@SEALED@", "generation_limit", "source_sha256", "浮简", "信标蜗牛"):
                self.assertNotIn(fragment, out.read_text())
