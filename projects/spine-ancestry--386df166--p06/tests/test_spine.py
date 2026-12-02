import io
import unittest
from pathlib import Path
from spine import ScoreError, Trace

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def parse(text):
    return Trace().read(io.StringIO(text))


class Ancestry(unittest.TestCase):
    def test_concurrent_transaction_hand_table(self):
        score = parse((EXAMPLES / "concurrent.krn").read_text())
        expected = {
            2: [(1,), (2,), (3,), (4,), (5,)],
            4: [(5,), (2,), (2,), (3,), (6,), (1,)],
            7: [(5,), (2, 3), (6,), (1,)],
            9: [(1,), (2, 3), (6,), (5,)],
            11: [],
        }
        for line, values in expected.items():
            self.assertEqual([score.nodes[n].roots for n in score.rows[line-1]["after"]], values)
        self.assertEqual(list(score.extract(6))[1:], [
            "6\t5\t8\t6\tword", "8\t3\t8\t6\t.", "10\t3\t8\t6\tend"])
        self.assertEqual(score.nodes[9].parents, (6, 7, 3))

    def test_guide(self):
        score = parse((EXAMPLES / "guide.hum").read_text())
        self.assertEqual([score.nodes[n].roots for n in score.rows[3]["nodes"]],
                         [(1,2), (3,), (3,), (4,), (4,)])

    def test_public_score(self):
        score = parse((EXAMPLES / "mozart.krn").read_text())
        self.assertIn("5\t2\t2\t2\t4c: 4f: 4a: 4cc:", list(score.extract(2)))

    def test_structural_errors(self):
        for score, message in [
            ("**a\t**a\n*x\t*", "exactly two"),
            ("**a\t**a\n*v\t*", "adjacent"),
            ("**a\t**b\n*v\t*v", "different exclusive"),
            ("**a\n*+\n*\t*", "added spine"),
            ("**a\n*^\n4c", "expected 2"),
            ("**a\t**a\n*^\t*M3/4", "share a row"),
            ("**a\n", "unterminated"),
            ("**a\n\n", "empty field"),
        ]:
            with self.subTest(score=score), self.assertRaisesRegex(ScoreError, message):
                parse(score)
