import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from journal import check, create, digest, predict
from ribbon import GraphError, Ribbon
from test_ribbon import all_three_edges, sample

base = Path(__file__).resolve().parent


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", str(base/"ribbon.py"), *map(str, args)],
                          text=True, input=stdin, capture_output=True)


class JournalTests(unittest.TestCase):
    def test_file_flow_and_malformed(self):
        graph = base / "examples/disjoint.json"
        itinerary = base / "examples/itinerary.json"
        with tempfile.TemporaryDirectory() as tmp:
            record = Path(tmp) / "work.json"
            source = cli("compose", graph, itinerary)
            self.assertEqual(source.returncode, 0, source.stderr)
            record.write_text(source.stdout)
            verify = cli("verify", record, "--source", graph, "--plan", itinerary)
            self.assertEqual(verify.returncode, 0, verify.stderr)
            status = json.loads(verify.stdout)
            self.assertEqual(status["operations"], json.loads(itinerary.read_text()))
            plain = cli("verify", record, "--graph-only")
            self.assertEqual(plain.returncode, 0, plain.stderr)
            inspect = cli("inspect", "-", stdin=plain.stdout)
            self.assertEqual(json.loads(inspect.stdout)["total"]["C"], 4)
            record.write_text('{"steps":[],"steps":null}')
            bad = cli("verify", record)
            self.assertEqual((bad.returncode, bad.stdout), (2, ""))
            self.assertIn("duplicate JSON key", bad.stderr)

    def test_operation_identity(self):
        g = sample("disjoint")
        plan = [{"op":"delete","edge":"bridge"}]
        rec = create(g, plan)
        self.assertEqual(check(rec, g, plan).data(), rec["steps"][0]["output"])
        with self.assertRaisesRegex(GraphError, "external operation plan"):
            check(rec, g, [{"op":"contract","edge":"bridge"}])
        with self.assertRaisesRegex(GraphError, "external source"):
            check(rec, sample("interlaced"), plan)
        for where, key, value in [("steps", "input_sha256","0"*64), ("steps","number",True),
                                  ("steps","operation",{"op":"delete","edge":"meridian"}),
                                  ("root","result_sha256","0"*64), ("root","journal_sha256","0"*64)]:
            changed = copy.deepcopy(rec)
            target = changed if where=="root" else changed["steps"][0]
            target[key] = value
            with self.subTest(key=key), self.assertRaises(GraphError):
                check(changed)

    def test_forged_plausible_result_with_recomputed_hashes(self):
        g = sample("sage-theta")
        rec = create(g, [{"op":"contract","edge":"two"}])
        row = rec["steps"][0]
        row["output"]["vertices"]["left"] = ["1","5","2","6"]  # reverse the rotation
        row["output_sha256"] = rec["result_sha256"] = digest(row["output"])
        rec["journal_sha256"] = digest({k:v for k,v in rec.items() if k!="journal_sha256"})
        with self.assertRaisesRegex(GraphError, "step 1: output"):
            check(rec)

    def test_provenance_split_empty_and_survivor(self):
        plan = json.loads((base/"examples/itinerary.json").read_text())
        rec = create(sample("disjoint"), plan)
        lineage = rec["provenance"]
        self.assertEqual(lineage["darts"]["p"], {"source_vertex":"west","final_vertex":"face/p"})
        self.assertEqual(lineage["darts"]["B"]["removed_at"], 2)
        self.assertEqual(lineage["final_discs"]["hub"], {"isolated":True,"original_vertices":["hub"]})
        self.assertEqual(rec["steps"][0]["discs"]["hub/split"]["interior"], ["B"])
        g = Ribbon({"vertices":{"u":["a","b"],"u/split":[]}, "edges":{"e":["a","b"]}})
        rec = create(g,[{"op":"contract","edge":"e"},{"op":"dual"}])
        events = rec["steps"][0]["discs"]
        self.assertEqual((events["u"]["from"], events["u"]["to"], events["u"]["interior"]),
                         ("a","b",[]))
        self.assertEqual((events["u/split#"]["from"], events["u/split#"]["to"]), ("b","a"))
        events["u"]["from"] = "b"
        with self.assertRaisesRegex(GraphError, "step 1: discs"):
            check(rec)

    def test_independent_verifier_and_direct_cli(self):
        for args, ops in [(["contract","two"],["contract"]), (["dual"],["dual"]),
                          (["double-dual"],["dual","dual"])]:
            res = cli(args[0], base/"examples/sage-theta.json", *args[1:], "--record")
            self.assertEqual(res.returncode, 0, res.stderr)
            record = json.loads(res.stdout)
            self.assertEqual([s["operation"]["op"] for s in record["steps"]], ops)
            with mock.patch.object(Ribbon,"edit",side_effect=AssertionError("producer called")), \
                 mock.patch.object(Ribbon,"dual",side_effect=AssertionError("producer called")):
                check(record)

    def test_reopen_original_default_reports(self):
        source = base/"examples/sage-theta.json"
        for op, arguments in [("dual",[]), ("double-dual",[]), ("delete",["two"]), ("contract",["two"])]:
            original = cli(op, source, *arguments)
            checked = cli("verify","-", "--source",source, stdin=original.stdout)
            self.assertEqual(checked.returncode, 0, checked.stderr)
        record = json.loads(original.stdout)
        for field, value in [("rotations_after", {"left":["1","5","2","6"]}),
                             ("edge","three"),("removed_darts",["2","4"])]:
            changed = copy.deepcopy(record)
            changed["witness"][field] = value
            proc = cli("verify","-","--source",source,stdin=json.dumps(changed))
            self.assertEqual((proc.returncode,proc.stdout), (2,""))
        changed = copy.deepcopy(record)
        changed["delta"]["F"] += 2
        self.assertIn("delta mismatch", cli("verify","-","--source",source,stdin=json.dumps(changed)).stderr)
        ring = record["graph"]["vertices"]["left"]
        record["graph"]["vertices"]["left"] = ring[1:]+ring[:1]
        self.assertEqual(cli("verify","-","--source",source,stdin=json.dumps(record)).returncode, 0)
        record["graph"]["vertices"]["left"] = ["1","5","2","6"]
        self.assertIn("rotation", cli("verify","-","--source",source,stdin=json.dumps(record)).stderr)

    def test_reviewers_four_disc_chain_and_repeated_edge(self):
        g = sample("disjoint")
        plan = json.loads((base/"examples/four-isolates.json").read_text())
        record = create(g, plan)
        result = check(record,g,plan)
        self.assertEqual(result.vertices, {k:[] for k in ("atoll","west","hub","hub/split")})
        self.assertEqual(record["provenance"]["final_discs"]["west"]["original_vertices"], ["east","west"])
        self.assertEqual(record["steps"][2]["euler"]["chi_capped"], 8)
        with self.assertRaisesRegex(GraphError,"step 4: unknown edge"):
            create(g, plan + [{"op":"delete","edge":"longitude"}])
        record["steps"][1]["delta"]["C"] += 1
        with self.assertRaisesRegex(GraphError,"step 2: delta mismatch"):
            check(record)

    def test_all_small_transitions_and_chmutov(self):
        count = 0
        for g in all_three_edges():
            for spec in ([{"op":"dual"}] + [{"op":op,"edge":e} for e in g.edges
                                                    for op in ("contract","delete")]):
                expected, discs = predict(g,spec)
                actual, _ = g.dual() if spec["op"]=="dual" else g.edit(spec["op"],spec["edge"])
                self.assertEqual(actual.data(), expected.data())
                self.assertEqual(set(discs), set(actual.vertices))
                count += 1
        self.assertEqual(count, 5040)
        g = sample("chmutov-triangle")
        # Chmutov §4 partial dual rotation (16)(2453); deleting darts 3,4 leaves (16)(25).
        after = check(create(g,[{"op":"contract","edge":"34"}]))
        self.assertEqual(sorted(after.vertices.values()), [["1","6"],["2","5"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
