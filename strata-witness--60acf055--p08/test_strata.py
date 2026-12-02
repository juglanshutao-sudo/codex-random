import csv
import io
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from strata import analyze, read_rows

HERE = Path(__file__).parent
FIELDS = "left,relation,right,source\n"


def as_csv(claims):
    text = io.StringIO()
    text.write(FIELDS)
    for i, claim in enumerate(claims):
        csv.writer(text).writerow((*claim, f"sheet {i}"))
    return text.getvalue().encode()


def reachable(edges, nodes):
    # Floyd-Warshall; independent of the program's traversal and reduction.
    result = set(edges)
    for k in nodes:
        for a in nodes:
            for b in nodes:
                if (a, k) in result and (k, b) in result:
                    result.add((a, b))
    return result


class Audit(unittest.TestCase):
    def test_all_forward_dags_of_four_nodes(self):
        nodes = list("abcd")
        candidates = list(itertools.combinations(nodes, 2))
        for mask in range(1 << len(candidates)):
            original = {e for bit,e in enumerate(candidates) if (mask >> bit) & 1}
            claims = [(a, "context", "") for a in nodes] + [(a, "before", b) for a,b in sorted(original)]
            report = analyze(as_csv(claims))
            kept = {(e["earlier"],e["later"]) for e in report["edges"] if e["status"] == "kept"}
            self.assertEqual(reachable(kept,nodes),reachable(original,nodes))
            for edge in kept:
                self.assertNotIn(edge, reachable(kept - {edge}, nodes))
            self.check_paths(report)

    def check_paths(self, report):
        records = {r["line"]: r for r in report["rows"]}
        groups = {n:g for g,ns in report["groups"].items() for n in ns}
        kept = {(e["earlier"],e["later"]) for e in report["edges"] if e["status"] == "kept"}
        cases = [(w,False) for e in report["edges"] for w in e.get("alternatives", [])]
        cases += [(w,True) for c in report["conflicts"] for w in c["witnesses"]]
        for w, closed in cases:
            rec = records[w["line"]]
            at = rec["a"]
            for s in w["steps"]:
                row = records[s["line"]]
                self.assertTrue(row["fields"]["source"])
                self.assertEqual(s["from"],at)
                self.assertEqual(s["relation"],row["kind"])
                if row["kind"]=="equal":
                    self.assertEqual({s["from"],s["to"]},{row["a"],row["b"]})
                else:
                    self.assertEqual((s["from"],s["to"]),(row["a"],row["b"]))
                    if not closed:
                        self.assertIn((groups[s["from"]],groups[s["to"]]),kept)
                at = s["to"]
            self.assertEqual(at, rec["a"] if closed else rec["b"])
            if closed:
                self.assertEqual(w["steps"][0]["line"],w["line"])

    def test_equality_hidden_redundancy_and_conflict(self):
        raw = as_csv([("W","equal","E"),("W","before","A"),("A","before","B"),
                      ("E","before","B"),("X","equal","Y"),("Z","equal","Y"),
                      ("Z","before","X"),("M","context",""),("Z","before","Q")])
        r = analyze(raw)
        self.assertEqual(r["groups"]["X"],["X","Y","Z"])
        self.assertEqual(r["matrix_groups"],["A","B","E","M","Q"])
        self.assertEqual([s["line"] for s in r["conflicts"][0]["witnesses"][0]["steps"]],[8,6,7])
        redundant, = [e for e in r["edges"] if e["status"]=="redundant"]
        self.assertEqual([s["line"] for s in redundant["alternatives"][0]["steps"]],[2,3,4])
        self.assertEqual([e["lines"] for e in r["edges"] if e["status"]=="withheld"],[[10]])
        self.check_paths(r)

    def test_provenance_across_scc_and_every_self_loop(self):
        r = analyze(as_csv([("E","equal","W"),("W","before","A"),("A","before","E"),
                             ("W","after","A"),("S","before","S"),("T","before","S")]))
        self.assertEqual([c["groups"] for c in r["conflicts"]],[["A","E"],["S"]])
        self.assertEqual(sorted(w["line"] for c in r["conflicts"] for w in c["witnesses"]), [3,4,5,6])
        self.check_paths(r)

    def test_reader_keeps_extra_fields_physical_lines_unicode(self):
        raw = ('\ufeffleft,right,relation,source,memo\r\n001,002,Above,"sheet\r\n18",x\r\n'
               '\r\n002,003,below,表号 3,y\r\n').encode()
        rows = read_rows(raw)
        self.assertEqual([(r["line"],r["end_line"]) for r in rows],[(2,3),(5,5)])
        self.assertEqual((rows[0]["a"],rows[0]["b"]),("002","001"))
        self.assertEqual(rows[0]["fields"]["memo"],"x")

    def test_cli_archive_workflow(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)/"run"
            def run(file):
                return subprocess.run([sys.executable,"-B",str(HERE/"strata.py"),str(HERE/"examples"/file),
                                       "--out",str(out)],capture_output=True)
            self.assertEqual(run("unresolved-term.csv").returncode,2)
            self.assertFalse(out.exists())
            self.assertEqual(run("riverside.csv").returncode,1)
            data = (HERE/"examples/riverside.csv").read_bytes()
            self.assertEqual((out/"input.csv").read_bytes(),data)
            saved = json.loads((out/"audit.json").read_text())
            self.check_paths(saved)
            self.assertEqual(len(saved["conflicts"]),2)
            self.assertIn("T4-025",(out/"matrix.dot").read_text())
            self.assertNotIn("T3-010",(out/"matrix.dot").read_text())
            prior = {f.name:f.read_bytes() for f in out.iterdir()}
            self.assertEqual(run("riverside-checked.csv").returncode,2)
            self.assertEqual(prior,{f.name:f.read_bytes() for f in out.iterdir()})
            out = Path(td)/"signed"
            self.assertEqual(run("riverside-checked.csv").returncode,0)
            self.check_paths(json.loads((out/"audit.json").read_text()))

    def test_reject_invalid_evidence(self):
        for row in ["A,before,B,","A,maybe,B,s","A,before,,s","A,context,B,s",
                    "A,before,B,s,extra", 'A,before,"B,s']:
            with self.assertRaises((ValueError,csv.Error)):
                read_rows((FIELDS+row).encode())


if __name__ == "__main__":
    unittest.main()
