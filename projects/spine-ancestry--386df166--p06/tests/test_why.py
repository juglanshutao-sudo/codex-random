import io
import json
import unittest
from pathlib import Path
from spine import Trace
from test_review import run

HERE = Path(__file__).resolve().parents[1]
EXAMPLE = HERE / "examples/concurrent.krn"


class ReverseLookup(unittest.TestCase):
    def test_merge_parents_and_source_fields(self):
        result = run("why", str(EXAMPLE), "8", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        why = json.loads(result.stdout)
        self.assertEqual(why["field"], dict(line=8, column=2, token="4c", node=9, roots=[2,3]))
        events = {event["number"]: event for event in why["events"]}
        self.assertEqual(set(events), {2, 3, 6, 7, 9})
        self.assertEqual(events[9]["parents"], [6, 7, 3])
        self.assertEqual(events[9]["input_fields"], [{"column": i, "token": "*v"} for i in (2, 3, 4)])
        self.assertEqual(events[2]["birth"], [2, 2])
        self.assertEqual(events[3]["birth"], [2, 3])

    def test_independent_new_root_and_nonadjacent_exchange(self):
        score = Trace().read(io.StringIO(EXAMPLE.read_text()))
        self.assertEqual([e["event"] for e in score.why(10,3)["events"]], ["add"])
        self.assertEqual(score.why(10,1)["moves"], [
            {"line": 4, "node": 1, "from": 1, "to": 6, "operator": "*x"},
            {"line": 7, "node": 1, "from": 6, "to": 4, "operator": "*"},
            {"line": 9, "node": 1, "from": 4, "to": 1, "operator": "*x"},
        ])

    def test_all_forward_and_reverse_results_agree(self):
        for file in (EXAMPLE, HERE/"examples/guide.hum", HERE/"examples/mozart.krn"):
            with file.open() as records:
                score = Trace().read(records)
            forward = set()
            for root in range(1,score.root_count+1):
                for record in list(score.extract(root))[1:]:
                    line, col, _, _, token = record.split("\t")
                    forward.add((int(line), int(col), token, root))
            reverse = set()
            for record in score.rows:
                if record['kind'] != "data":
                    continue
                for col in range(1,len(record["tokens"])+1):
                    proof = score.why(record["line"],col)
                    for event in proof["events"]:
                        if not event["parents"]:
                            reverse.add((record["line"],col,proof["field"]["token"],event["roots"][0]))
            self.assertEqual(forward, reverse)

    def test_invalid_coordinates(self):
        for line, col in [(0,1),(12,1),(1,1),(6,0),(6,7)]:
            with self.subTest(line=line,col=col):
                result = run("why",str(EXAMPLE),str(line),str(col))
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout,b"")
