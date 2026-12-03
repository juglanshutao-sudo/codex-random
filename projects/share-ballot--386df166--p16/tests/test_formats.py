import io
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from election import load, read_election
from ledger import solve
from pabulib import read_pb
from verify import verify


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/"examples/quayside.pb").read_text()

    def parse(self, text):
        return read_pb(io.StringIO(text, newline=""))

    def test_exact_same_certificate(self):
        self.assertEqual(solve(self.parse(self.text)), load(ROOT/"examples/quayside.ledger.json"))

    def test_rejected_inputs(self):
        for bad in (self.text.replace("approval", "ordinal"), self.text.replace("num_votes;4", "num_votes;5"),
                    self.text.replace("voter_id;vote", "voter_id;voter_id"),
                    self.text.replace("d;bench,map", "a;bench,map"), self.text.replace("a;ramp,bench", "a;bogus"),
                    self.text.replace("VOTES\n", "META\n"), self.text.replace("voter_id;vote", "voter_id;vote;extra")):
            with self.subTest(), self.assertRaises(ValueError):
                self.parse(bad)

    def test_reorder_quoted_multiline(self):
        text = self.text.replace("project_id;name;cost", "cost;project_id;name")
        rows = text.splitlines()
        a, b = rows.index("cost;project_id;name")+1, rows.index("VOTES")
        rows[a:b] = ['8;ramp;"Access;\nramp"', '3;bench;Bench', '2;shade;Shade', '3;map;Map']
        self.assertEqual(self.parse("\n".join(rows)).fingerprint,self.parse(self.text).fingerprint)

    def test_blank_ballot_and_zero_budget(self):
        e = self.parse(self.text.replace("12.0", "0").replace("d;bench,map","d;"))
        ledger = solve(e)
        verify(e, ledger)
        self.assertEqual(ledger["rounds"], [])
        self.assertEqual(ledger["stop"]["reason"], "budget-exhausted")

    def test_spend_whole_wallet_cap_uniqueness(self):
        e = read_election(load(ROOT/"examples/tie.json"))
        ledger = solve(e)
        ledger["rounds"][0]["caps"]["paths"] = "100"
        with self.assertRaises(ValueError):
            verify(e, ledger)
