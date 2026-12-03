import hashlib
import unittest
from pathlib import Path

from replay import compare, read_json

EX = Path(__file__).resolve().parents[1] / "examples"
UP = EX / "upstream"


class OutputTest(unittest.TestCase):
    def reports(self, board, log):
        return compare(board, log, [read_json(UP / "100.json"), read_json(UP / "120.json")])

    def test_unmodified_upstream_links_page(self):
        path = UP / "links-root.obf"
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "d3327de0bf896214947cf4fc1153a9050d0fe2dc2516fced0221449002f566f5")
        log = read_json(UP / "links-log.json")
        report = self.reports(read_json(path), log)
        self.assertEqual(log["trials"][0]["target"], 2)
        a,b = [r["trials"][0] for r in report["simulated_runs"]]
        self.assertEqual((a["selection"]["button"],b["selection"]["button"]), ("2","1"))
        self.assertEqual((a["outcome"],b["outcome"]), ("hit","wrong"))
        for t in (a,b):
            self.assertEqual(t["modeled_output"]["status"],"unmodeled")
            self.assertIsNone(t["matches_logged_output"])

    def test_upstream_actions_projection(self):
        report = self.reports(read_json(UP/"actions-projection.obf"),read_json(UP/"actions-log.json"))
        cases = report["simulated_runs"][1]["trials"]
        self.assertEqual([t["matches_logged_output"] for t in cases], [None,None,None,None])
        self.assertEqual([t["modeled_output"]["status"] for t in cases],
                         ["unmodeled"] * 4)

    def test_text_and_absence_of_observations(self):
        board = read_json(UP/"links-root.obf")
        btn = board["buttons"][1]
        btn.pop("load_board")
        btn.update(label="cat",vocalization="feline")
        log = read_json(UP/"links-log.json")
        def run():
            return self.reports(board,log)["simulated_runs"][0]["trials"][0]
        self.assertIs(run()["matches_logged_output"],False)
        log["trials"][0]["observed"]=2
        self.assertIs(run()["matches_logged_output"],True)
        del log["trials"][0]["observed"]
        self.assertIsNone(run()["matches_logged_output"])
        model = self.reports(board,log)["button_models"]["2"]
        self.assertEqual((model["label"],model["vocalization"]),("cat","feline"))
        for k,v in (("actions",[":clear"]),("sound_id",0)):
            btn[k]=v
            self.assertEqual(run()["modeled_output"]["status"],"unmodeled")
            del btn[k]
