"""Run with python3 -B -m unittest -v from this directory."""
from collections import deque
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from census import replay, scan_candidates
from corners import (CORNERS, FACES, IDENTITY, SOLVED, ZERO, InputIssue, State,
                     decode, inverse, normalize, parse_moves)
import sticker_oracle

HERE = Path(__file__).resolve().parent


def sample(name):
    return normalize((HERE / "examples" / (name + ".txt")).read_text())


def cli(*args, stdin=None):
    return subprocess.run([sys.executable, "-B", "census.py", *args], cwd=HERE,
                          input=stdin, capture_output=True, text=True, check=False)


class CensusTests(unittest.TestCase):
    def test_reference_f_turn(self):
        # Published F at the cubie level, Kociemba. Plus an outside-view net.
        state = decode(SOLVED).quarter("F")
        self.assertEqual(tuple(CORNERS[i] for i in state.pieces),
                         ("UFL", "DLF", "ULB", "UBR", "URF", "DFR", "DBL", "DRB"))
        self.assertEqual(state.twists, (1, 2, 0, 0, 2, 1, 0, 0))
        self.assertEqual(state.facelets(), "UULLURURFFFFRRDDLDLDBBBB")

    def test_geometric_generators(self):
        for face in FACES:
            with self.subTest(face=face):
                targets = sticker_oracle.TARGET[face]
                self.assertEqual(sorted(targets), list(range(24)))
                self.assertEqual(sum(i != dst for i, dst in enumerate(targets)), 12)
                state = decode(SOLVED)
                stickers = SOLVED
                for n in range(4):
                    state = state.quarter(face)
                    stickers = sticker_oracle.quarter(stickers, face)
                    self.assertEqual(state.facelets(), stickers)
                    self.assertEqual(decode(stickers), state)
                self.assertEqual(stickers, SOLVED)

    def test_state_samples_and_inverse(self):
        rng = random.Random(20261201)
        for _ in range(256):
            pieces = list(IDENTITY)
            rng.shuffle(pieces)
            twists = [rng.randrange(3) for _ in range(7)]
            twists.append(-sum(twists) % 3)
            start = State(tuple(pieces), tuple(twists))
            self.assertEqual(decode(start.facelets()), start)
            moves = [(rng.choice(FACES), rng.randint(1, 3)) for _ in range(24)]
            s, state = replay(start.facelets(), start, moves)
            self.assertEqual(decode(s), state)
            self.assertEqual(replay(s, state, inverse(moves)), (start.facelets(), start))

    def test_anchored_distance_shells(self):
        # Independent published face-turn distances, quotient fixed by holding DBL.
        expected = (1, 9, 54, 321, 1847)
        layer = deque([SOLVED])
        seen = {SOLVED}
        counts = [1]
        for distance in range(1, len(expected)):
            for _ in range(len(layer)):
                s = layer.popleft()
                for face in "URF":
                    t = s
                    for _ in range(3):
                        t = sticker_oracle.quarter(t, face)
                        if t not in seen:
                            seen.add(t)
                            layer.append(t)
            counts.append(len(layer))
        self.assertEqual(tuple(counts), expected)

    def test_constructive_odd_transposition(self):
        moves = parse_moves("U' R U R' U' R' F R2 U' R' U' R U R' F' U")
        s, state = replay(SOLVED, decode(SOLVED), moves)
        self.assertEqual(s, sample("odd-swap"))
        self.assertEqual(state.pieces, (1, 0, 2, 3, 4, 5, 6, 7))
        self.assertEqual(state.twists, ZERO)

    def test_corner_failures(self):
        mirror = list(SOLVED)
        mirror[4], mirror[9] = mirror[9], mirror[4]  # R1 and F2 of URF
        unknown = list(SOLVED)
        unknown[4], unknown[8] = unknown[8], unknown[4]  # R1 of URF and F1 of UFL
        cases = [("".join(mirror), "mirror"), ("".join(unknown), "unknown-corner"),
                 (sample("single-twist"), "twist-sum"), (sample("duplicate-pieces"), "inventory"),
                 ("R" + SOLVED[1:], "color-count")]
        for facelets, code in cases:
            with self.subTest(code=code), self.assertRaises(InputIssue) as ctx:
                decode(facelets)
            self.assertEqual(ctx.exception.code, code)
            self.assertTrue(ctx.exception.witness)

    def test_file_replay_and_inverse(self):
        cmd = ("turn", "R U2 F' L")
        forward = cli(*cmd, "--format", "facelets")
        self.assertEqual(forward.returncode, 0)
        self.assertEqual(forward.stdout.strip(), sample("scramble"))
        back = cli(*cmd, "--from", "-", "--undo", "--format", "facelets", stdin=forward.stdout)
        self.assertEqual(back.returncode, 0)
        self.assertEqual(back.stdout.strip(), SOLVED)
        empty = cli("turn", "", "--from", "examples/scramble.txt", "--format", "json")
        self.assertEqual(json.loads(empty.stdout)["facelets"], sample("scramble"))

    def test_input_contract(self):
        for raw, code in [("", "length"), (SOLVED + "U", "length"), ("X"+SOLVED[1:], "symbol")]:
            result = cli("inspect", "--format", "json", stdin=raw)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["error"], code)
        for bad in ("2", "R2'", "RR3", "(RU)2", "r", "R '"):
            result = cli("turn", bad, "--format", "json")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(json.loads(result.stdout)["error"], "notation")
        missing = cli("inspect", "no-such-facelet-file", "--format", "json")
        self.assertEqual(missing.returncode, 2)
        self.assertEqual(json.loads(missing.stdout)["error"], "file")

    def test_scan_hypotheses(self):
        attempted = cli("inspect", "examples/rolled-up-scan.txt", "--check-scan", "--format", "json")
        self.assertEqual(attempted.returncode, 1)
        self.assertEqual(json.loads(attempted.stdout)["scan_candidates"],
                         [{"face": "U", "clockwise_degrees": 270, "facelets": sample("scramble")}])
        self.assertEqual(scan_candidates(sample("single-twist")), [])
        self.assertEqual(parse_moves("RF2U′"), parse_moves("R F2 U'"))


if __name__ == "__main__":
    unittest.main()
