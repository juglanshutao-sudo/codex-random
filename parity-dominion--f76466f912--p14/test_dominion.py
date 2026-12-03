"""Independent positional-strategy product oracle and public-interface checks."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from arena import Vertex, game_text, read_game, read_solution, solution_text
from solver import solve
from verify import verify
from replay import audit_play, play

BASE = Path(__file__).resolve().parent


def eventual_winner(game, moves, v):
    trail = []
    while v not in trail:
        trail.append(v)
        v = moves[v]
    return max(game[w].priority for w in trail[trail.index(v):]) % 2


def policies(game, player):
    owned = [v for v in game if game[v].owner == player]
    return [dict(zip(owned, moves)) for moves in product(*(game[v].edges for v in owned))]


def oracle(game, solution):
    both = [policies(game, p) for p in (0, 1)]
    regions = [set(), set()]
    for player in (0, 1):
        claimed = {v for v in game if solution[v][0] == player}
        strategy = {v: solution[v][1] for v in claimed if game[v].owner == player}
        # Unspecified decisions only occur in vertices outside the claimed region.
        complete = next(s for s in both[player] if strategy.items() <= s.items())
        for policy in both[player]:
            guaranteed = set(game)
            for rival in both[1-player]:
                moves = policy | rival
                guaranteed &= {v for v in game if eventual_winner(game, moves, v) == player}
            regions[player].update(guaranteed)
            if policy == complete:
                assert claimed <= guaranteed, (game, solution, policy, guaranteed)
        assert regions[player] == claimed, (game, player, claimed, regions[player])
    assert not regions[0] & regions[1] and regions[0] | regions[1] == set(game)


class Checks(unittest.TestCase):
    def setUp(self):
        self.game = read_game((BASE / "examples/handshake.pg").read_text())

    def assess(self, game):
        solution = solve(game)
        self.assertTrue(verify(game, solution)["valid"])
        oracle(game, solution)

    def test_all_one_and_two_vertex_games(self):
        for n in (1, 2):
            choices = [tuple(v for v in range(n) if (mask >> v) & 1) for mask in range(1, 2**n)]
            for prs, owners, edges in product(product(range(3), repeat=n),
                                               product(range(2), repeat=n), product(choices, repeat=n)):
                self.assess({v: Vertex(prs[v], owners[v], edges[v]) for v in range(n)})

    def test_seeded_games(self):
        rng = random.Random(714)
        for _ in range(280):
            n = rng.randrange(3, 8)
            self.assess({v: Vertex(rng.randrange(8), rng.randrange(2),
                                  tuple(rng.sample(range(n), rng.randint(1, 2)))) for v in range(n)})

    def test_lasso_replays(self):
        cert = read_solution((BASE / "examples/bad-policy.sol").read_text())
        result = verify(self.game, cert)
        self.assertEqual(result["reason"], "losing-cycle")
        prefix, cycle = result["prefix"], result["cycle"]
        self.assertEqual(prefix[-1], cycle[0])
        self.assertEqual(cycle[0], cycle[-1])
        self.assertEqual(max(self.game[v].priority for v in cycle), result["max_priority"])
        self.assertNotEqual(result["player"], result["max_priority"] % 2)
        for v, w in zip(prefix + cycle[1:], prefix[1:] + cycle[1:]):
            self.assertIn(w, self.game[v].edges)
            if self.game[v].owner == result["player"]:
                self.assertEqual(cert[v][1], w)
        self.assertIn(4, self.game[2].edges)
        self.assertNotIn(4, cycle)  # higher even priority is in the surrounding SCC

    def test_certificate_contract(self):
        cert = solve(self.game)
        for v, row, reason in [(1, (0, None), "missing-or-illegal-strategy"),
                               (1, (0, 6), "missing-or-illegal-strategy"),
                               (2, (0, 1), "unexpected-strategy"),
                               (4, (1, None), "region-escape")]:
            changed = cert | {v: row}
            self.assertEqual(verify(self.game, changed)["reason"], reason)
        del cert[6]
        self.assertEqual(verify(self.game, cert)["reason"], "partition")

    def test_opponent_exit(self):
        game = {0: Vertex(0, 1, (0, 1)), 1: Vertex(1, 1, (1,))}
        report = verify(game, {0: (0, None), 1: (1, 1)})
        self.assertEqual(report["path"], [0, 1])

    def test_transient_high_priority(self):
        game = {0: Vertex(100, 0, (1,)), 1: Vertex(3, 1, (1,))}
        self.assertEqual(solve(game), {0: (1, None), 1: (1, 1)})

    def test_limits_and_exchange(self):
        for invalid in ("", "0 2 0 ;", "0 0 0 1;", "0 -1 0 0;", "0 1 2 0;",
                        "0 2 0 0,0;", "0 0 0 0;\n0 0 1 0;", "parity 9;\n0 0 0 0;"):
            with self.assertRaises(ValueError):
                read_game(invalid)
        with self.assertRaisesRegex(ValueError, "budget"):
            solve(self.game, max_calls=1)
        self.assertEqual(read_game(game_text(self.game)), self.game)
        cert = solve(self.game)
        self.assertEqual(read_solution(solution_text(cert)), cert)

    def test_all_sample_starts_and_both_players_policies(self):
        cert = solve(self.game)
        for start in self.game:
            for even in policies(self.game, 0):
                for odd in policies(self.game, 1):
                    both = even | odd
                    pairs = [list(pair) for pair in both.items()]
                    report = play(self.game, cert, start, pairs)
                    self.assertEqual(report["winner"], eventual_winner(self.game, both, start))
                    self.assertTrue(audit_play(self.game, cert, report)["valid"])
            default = play(self.game, cert, start, [])
            self.assertEqual(default["winner"], cert[start][0])
        transient = {0: Vertex(100, 0, (1,)), 1: Vertex(3, 1, (1,))}
        report = play(transient, solve(transient), 0, [])
        self.assertEqual(report["prefix"], [0, 1])
        self.assertEqual(report["cycle"], [1, 1])
        self.assertEqual(report["max_priority"], 3)

    def test_saved_play_and_tampering(self):
        cert = solve(self.game)
        report = json.loads((BASE/"examples/retry-play.json").read_text())
        self.assertTrue(audit_play(self.game, cert, report)["valid"])
        for key, value in (("start", 2), ("start", True), ("prefix", [0, 2]),
                           ("cycle", [1, 2]), ("cycle", [1, 2, 1, 2, 1]),
                           ("winner", 0), ("max_priority", 4), ("overrides", [[1, 3]]),
                           ("certified_winner", 1), ("overrides", [[1, 2], [1, 3]]),
                           ("cycle", [1, 999, 1]), ("decisions", None)):
            tampered = report | {key: value}
            self.assertFalse(audit_play(self.game, cert, tampered)["valid"])
        for key, value in (("source", "certificate"), ("owner", True), ("label", "other")):
            tampered = deepcopy(report)
            tampered["decisions"][1][key] = value
            self.assertFalse(audit_play(self.game, cert, tampered)["valid"])

    def test_replay_cli_errors(self):
        cmd = [sys.executable, "-B", str(BASE/"dominion.py"), "play", str(BASE/"examples/handshake.pg")]
        good = str(BASE/"examples/handshake.sol")
        bad = str(BASE/"examples/bad-policy.sol")
        for args, expected in [([good, "--start", "99"], 2),
                               ([good, "--start", "0", "--move", "2", "5"], 2),
                               ([good, "--start", "0", "--move", "1", "2", "--move", "1", "3"], 2),
                               ([bad, "--start", "2"], 1)]:
            run = subprocess.run(cmd+args, text=True, capture_output=True)
            self.assertEqual(run.returncode, expected)

    def test_edit_through_cli(self):
        cmd = [sys.executable, "-B", str(BASE / "dominion.py")]
        for edit in (["--priority", "3", "5"], ["--edge", "1", "3", "5"]):
            out = subprocess.run(cmd + ["edit", str(BASE/"examples/handshake.pg")] + edit,
                                 check=True, capture_output=True, text=True)
            changed = read_game(out.stdout)
            cert = solve(changed)
            self.assertEqual(cert[0][0], 1)
            self.assertTrue(verify(changed, cert)["valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
