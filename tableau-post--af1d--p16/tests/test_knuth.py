import itertools
import json
import unittest

from knuth import compare, normalization_moves
from tableau import forward
from test_cli import ROOT, run_cli


def apply_moves(word, moves):
    work = list(word)
    for offset, relation in moves:
        if not 1 <= offset <= len(work)-2:
            raise AssertionError(f"outside word at {offset}")
        i = offset - 1
        a, b, c = work[i:i+3]
        if relation == "K1" and (a <= c < b or b <= c < a):
            work[i:i+2] = b, a
        elif relation == "K2" and (b < a <= c or c < a <= b):
            work[i+1:i+3] = c, b
        else:
            raise AssertionError(f"illegal move {relation} at {offset} in {work}")
    return work


class KnuthClass(unittest.TestCase):
    def test_every_rewrite_is_legal_and_reaches_normal_form(self):
        for n in range(8):
            for letters in itertools.product(range(3), repeat=n):
                word = list(letters)
                p, _ = forward(word)
                normal = [value for row in reversed(p) for value in row]
                self.assertEqual(apply_moves(word, normalization_moves(word)), normal)

    def test_paths_between_two_non_normal_words_with_ties(self):
        representatives = {}
        for letters in itertools.product(range(3), repeat=6):
            word = list(letters)
            p, _ = forward(word)
            key = tuple(map(tuple, p))
            other = representatives.setdefault(key, word)
            report = compare(word, other, True)
            self.assertTrue(report["equivalent"])
            self.assertEqual(apply_moves(word, report["moves"]), other)
            representatives[key] = word

    def test_distinguishing_cell_when_shapes_match_or_differ(self):
        self.assertEqual(compare([1, 4], [1, 3])["different_cell"], [1, 2])
        self.assertEqual(compare([], [3]), {"equivalent": False, "different_cell": [1, 1], "left": None, "right": 3})
        self.assertEqual(compare([], [], True)["moves"], [])

    def test_original_words_from_cli(self):
        left = ROOT / "examples/same-p-a.json"
        right = ROOT / "examples/same-p-b.json"
        response = run_cli("knuth", left, right, "--moves")
        self.assertEqual(response.returncode, 0, response.stderr)
        report = json.loads(response.stdout)
        self.assertEqual(report["moves"], [[1, "K1"]])
        self.assertEqual(apply_moves(json.loads(left.read_text()), report["moves"]), json.loads(right.read_text()))
