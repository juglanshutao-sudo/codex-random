import json
from contextlib import closing
from math import fsum, log
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from benchmark.evaluate import metrics, read_rows, train_and_score
import desk
import model

HERE = Path(__file__).parent


class DeskTests(unittest.TestCase):
    def test_fit_feedback_contributions(self):
        idf = model.fit(["bank bank creek", "bank currency"])
        self.assertEqual(idf["bank"], 1)
        self.assertAlmostEqual(idf["creek"], 1 + log(3/2))
        docs = {d: model.vector(t, idf) for d, t in (("r","creek"), ("n","currency"))}
        q = model.feedback(model.vector("bank", idf), docs, {"r":"relevant","n":"nonrelevant"})
        self.assertEqual(set(q), {"bank","creek"})
        self.assertAlmostEqual(q["creek"]/q["bank"], 0.75)

    def test_close_move_reopen_and_correct(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "desk.sqlite"
            desk.create_session(path, HERE / "examples/records.csv", "bank")
            with closing(desk.open_session(path)) as db, db:
                original = desk.search(db, 0, True, 100)
                desk.record(db, "r1", "relevant", "evidence")
            moved = path.rename(path.with_name("copy.sqlite"))
            with closing(desk.open_session(moved)) as db, db:
                desk.record(db, "r2", "nonrelevant", "")
            with closing(desk.open_session(moved)) as db, db:
                self.assertEqual(desk.search(db, 0, True, 100), original)
                result = desk.search(db, 2, False, 100)
                self.assertEqual(result["eligible"], 6)
                for item in result["results"]:
                    self.assertAlmostEqual(fsum(item["contributions"].values()), item["score"])
                self.assertTrue(any(item["gain"] > 0 for item in result["results"]))
                desk.record(db, "r1", "clear", "mistaken ID")
            with closing(desk.open_session(moved)) as db:
                self.assertEqual(desk.search(db, 2, False, 100), result)
                self.assertEqual(desk.search(db, None, False, 100)["eligible"], 7)
                with self.assertRaises(ValueError):
                    desk.search(db, 4, True, 10)

    def test_comparison_matches_full_rank_and_replays_labels(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"session"
            desk.create_session(path, HERE / "examples/records.csv", "bank")
            for doc, label in (("r1","relevant"),("r2","nonrelevant"),("r1","clear")):
                with closing(desk.open_session(path)) as db, db:
                    desk.record(db, doc, label, "note")
            with closing(desk.open_session(path)) as db:
                for first, last, doc in ((0,2,"r3"), (1,3,"r1"), (2,2,"r2"), (3,1,"r1")):
                    audit = desk.compare(db, doc, first, last)
                    for version, name in ((first,"before"),(last,"after")):
                        rows = desk.search(db, version, True, 20)["results"]
                        match = next(row for row in rows if row["id"] == doc)
                        self.assertEqual(audit[name]["rank"], match["rank"])
                        self.assertEqual(audit[name]["label"], match["label"])
                        self.assertEqual(audit[name]["score"], match["score"])
                    self.assertAlmostEqual(fsum(t["change"] for t in audit["term_changes"]), audit["score_change"])
                    self.assertEqual([e["revision"] for e in audit["events_chronological"]],
                                     list(range(min(first,last)+1,max(first,last)+1)))
                inverse = desk.compare(db, "r1", 1, 3)
                self.assertEqual(inverse["rank_gain"], -audit["rank_gain"])
                self.assertEqual(inverse["score_change"], -audit["score_change"])
                self.assertEqual({t["term"]:t["change"] for t in inverse["term_changes"]},
                                 {t["term"]:-t["change"] for t in audit["term_changes"]})
                with self.assertRaises(ValueError):
                    desk.compare(db,"r1",-1,0)
                with self.assertRaises(ValueError):
                    desk.compare(db,"r1",0,4)
                with self.assertRaises(ValueError):
                    desk.compare(db,"unknown",0,2)

    def test_invalid_import_and_no_clobber(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"x.db"
            bad = Path(tmp)/"bad.csv"
            bad.write_text("id,title,text,source\n1,A,,X\n1,B,,X\n")
            with self.assertRaises(ValueError):
                desk.create_session(p, bad, "query")
            self.assertFalse(p.exists())
            p.write_bytes(b"preserve")
            with self.assertRaises(FileExistsError):
                desk.create_session(p, HERE / "examples/records.csv", "bank")
            self.assertEqual(p.read_bytes(), b"preserve")

    def test_out_of_vocabulary_and_feedback_recovery(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"d"
            desk.create_session(path, HERE / "examples/records.csv", "xyzxyz")
            with closing(desk.open_session(path)) as db, db:
                self.assertTrue(desk.search(db, 0, True, 1)["empty_query_vector"])
                desk.record(db, "r3", "relevant", "")
                self.assertGreater(desk.search(db, None, False, 1)["results"][0]["score"], 0)

    def test_heldout_firewall_and_metrics(self):
        titles, labels = read_rows(HERE / "benchmark/kitchenham-titles.csv")
        self.assertEqual((len(titles), sum(labels.values())), (1698,45))
        train = {k:t for k,t in titles.items() if int(k,16)%5}
        test = {k:t for k,t in titles.items() if k not in train}
        checks = []
        def reveal(doc):
            self.assertIn(doc, train)
            self.assertNotIn(doc, test)
            checks.append(doc)
            return labels[doc]
        with patch("benchmark.evaluate.fit", wraps=model.fit) as fitter:
            base, tuned, _ = train_and_score(train, test, reveal)
            self.assertEqual(list(fitter.call_args.args[0]), list(train.values()))
        self.assertEqual(len(set(checks)),20)
        self.assertEqual({k for k,_ in base},set(test))
        self.assertEqual({k for k,_ in tuned},set(test))
        self.assertEqual(metrics([("b",1),("a",0)], {"b":0,"a":1}), (0.5,1))
