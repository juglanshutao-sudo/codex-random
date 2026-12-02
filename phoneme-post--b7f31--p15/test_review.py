import contextlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from corrections import apply, decide
from engine import corpus
from phoneme import main
from storage import atomic_text


def invoke(args):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        main([str(a) for a in args])


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tsv = self.root/"source.tsv"
        self.tsv.write_text("a\tA\nab\tA B\nab\tAX B\nb\tB\n")
        self.model = self.root/"model.json"
        invoke(["train", self.tsv, self.model])
        self.blob = json.loads(self.model.read_text())
        self.test = self.root/"held.tsv"
        self.test.write_text("ba\tB A\n")
        self.single = self.root/"single.json"
        invoke(["train", self.tsv, self.single, "--max-graph", 1])

    def test_cli_refuses_all_input_output_aliases(self):
        inputs = (self.tsv, self.test, self.model, self.single)
        original = [p.read_bytes() for p in inputs]
        for idx, source in enumerate(inputs):
            sym, hard = self.root/f"sym{idx}", self.root/f"hard{idx}"
            sym.symlink_to(source)
            os.link(source, hard)
            for alias in [source, sym, hard]:
                argv = (["train", self.tsv, alias] if source == self.tsv else
                        ["evaluate", self.model, self.test, "--single", self.single, "--pairs", alias])
                with self.assertRaises(SystemExit) as exc:
                    invoke(argv)
                self.assertEqual(exc.exception.code, 2)
            self.assertEqual([p.read_bytes() for p in inputs], original)

    def test_rollback_partial_output(self):
        dest = self.root/"output.txt"
        dest.write_text("previous")
        with self.assertRaises(OSError):
            with atomic_text(dest) as staged:
                staged.write("partial")
                raise OSError("interrupted")
        self.assertEqual(dest.read_text(), "previous")
        self.assertFalse(list(self.root.glob(".output.txt.*")))

    def test_reopen_replay_replace_add_and_retrain(self):
        decision, typed = [self.root/n for n in ["one.json","two.json"]]
        output = self.root/"merged.tsv"
        invoke(["correct", self.model, "AB", decision, "--candidate", 1, "--policy","replace"])
        accepted = tuple(json.loads(decision.read_text())["accepted"])
        orig = decision.read_bytes()
        with self.assertRaises(SystemExit):
            invoke(["correct", self.model, "ab", decision, "--phones", "AM B"])
        self.assertEqual(orig, decision.read_bytes())
        invoke(["correct", self.model, "b", typed, "--phones", "P"])
        invoke(["apply", self.model, self.tsv, output, decision, typed, "--heldout",self.test])
        self.assertEqual(corpus(output)["ab"], [accepted])
        self.assertEqual(corpus(output)["b"], [("B",),("P",)])
        updated = self.root/"updated.json"
        invoke(["train", output, updated])
        invoke(["evaluate", updated, self.test])

    def test_reject_mismatch_forged_candidate_and_heldout(self):
        lex = corpus(self.tsv)
        doc = decide(self.blob, "ab", candidate=1)
        dest = self.root/"existing.tsv"
        dest.write_text("preserved")
        for d, source, held in [
            ({**doc,"source_model":"stale"}, lex, {}),
            ({**doc,"accepted":["invented"]}, lex, {}),
            (doc, {"a":[("A",)]}, {}),
            (decide(self.blob,"ba",phones=["B","A"]), lex, corpus(self.test))
        ]:
            with self.assertRaises(ValueError):
                apply(self.blob, source, [d], held, dest)
            self.assertEqual(dest.read_text(), "preserved")
        with self.assertRaises(ValueError):
            apply(self.blob, lex, [doc,doc], {}, dest)


if __name__ == "__main__":
    unittest.main()
