import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from railway import HOME, Match, State, arrive, computer, goal, label, load_file, named, outcome, read_score, runs
from play import snapshot


class Lines(unittest.TestCase):
    def file(self,name):
        return load_file(HOME/f"examples/{name}.json")

    def test_expected_final_positions(self):
        expected = {
            "junction":("north-arrival",{"C2":"32","A3":"21","B3":"21","S":"23"}),
            "vacancy":("north-arrival",{"A4":"12","B4":"32","D4":"13","E4":"21","E5":"23","S":"31"}),
            "switchback":("north-arrival",{"C1":"12","A2":"13","A3":"23","C3":"32","S":"13"}),
            "blocked":("south-blockade",{"A1":"32","B1":"31","C1":"32","A2":"31","B2":"23","C2":"32"}),
            "threefold":("draw-repetition",{"A2":"12"})
        }
        for name,(result,tiles) in expected.items():
            with self.subTest(name=name):
                score=self.file(name)
                board=snapshot(score,len(score["moves"]))
                self.assertEqual((board["result"],board["stations"]),(result,tiles))
                self.assertEqual(board["routes"],[])

    def test_uses_old_face_and_flips_when_whole_route_lands(self):
        game=Match({"size":3,"turn":"south","stations":{"A1":"12","B1":"21"}})
        with self.assertRaises(ValueError):game.play(["A1","B1","B2"])
        original=game.state
        game.play(["A1","B1","B2","A2"])
        self.assertEqual(original.tiles[1],"21")
        self.assertEqual((game.state.tiles[1],game.state.tiles[3]),("12","12"))
        direct=Match({"size":3,"turn":"south","stations":{"A1":"12","B1":"21"}})
        direct.play(["A1","A2"])
        self.assertNotEqual(game.state,direct.state)

    def test_simultaneous_multiple_relay_changes(self):
        score=self.file("junction")
        m=Match(score["opening"]);before=m.state
        m.play(score["moves"][0])
        self.assertGreaterEqual(len(m.record[0].relays),2)
        for i in m.record[0].relays:
            self.assertEqual(m.state.tiles[i],before.tiles[i][::-1])
        self.assertEqual(m.state.tiles[m.record[0].path[-1]],before.tiles[m.record[0].path[0]])
        self.assertEqual(m.record[0].path[-1],m.record[0].path[0])

    def test_threefold_depends_on_turn_and_both_faces(self):
        d=self.file("threefold");m=Match(d["opening"])
        for path in d["moves"][:3]:m.play(path);self.assertEqual(m.result,"")
        m.play(d["moves"][-1]);self.assertEqual(m.result,"draw-repetition")
        from collections import Counter
        counts=Counter({m.state:3})
        self.assertFalse(outcome(State(3,m.state.tiles,"north"),counts))
        changed=tuple("13" if tile=="12" else tile for tile in m.state.tiles)
        self.assertFalse(outcome(State(3,changed,"south"),counts))
        with self.assertRaises(ValueError):m.play(d["moves"][0])

    def test_invalid_prefix_goal_track_and_nearest_rank(self):
        m=Match({"size":3,"turn":"south","stations":{"B1":"12","A3":"31"}})
        for path in (["B1","N"],["A3","A2"],["A3","A2","A3","B3"],["A3","S"],["A3","B2"]):
            with self.subTest(path=path),self.assertRaises(ValueError):m.play(path)
        self.assertEqual(m.positions,[m.initial])

    def test_oracle_board_and_computer_choose_counterplay(self):
        for name in ("switchback","vacancy","junction"):
            d=self.file(name);start=Match(d["opening"])
            defensive=computer(start);start.play(named(start.initial.n,defensive.path))
            self.assertFalse(any(r.path[-1]==goal(start.state) for r in runs(start.state)),name)
            trap=Match(d["opening"]);trap.play(d["moves"][0])
            riposte=computer(trap);trap.play(named(trap.state.n,riposte.path))
            self.assertEqual(trap.result,"north-arrival",name)

    def test_handmade_or_corrupt_score(self):
        self.assertEqual(Match({"size":3,"turn":"north","stations":{}}).result,"south-blockade")
        for opening in ({"size":3,"turn":"north","stations":{"N":"12"}},
                        {"size":5,"turn":"north","stations":{"A1":"22"}},
                        {"size":4,"turn":"south","stations":{}}):
            with self.assertRaises(ValueError):Match(opening)
        score=self.file("junction");score["moves"].append(["B1","N"])
        with self.assertRaisesRegex(ValueError,"Move 3"):snapshot(score,0)
        with self.assertRaises(ValueError):snapshot(self.file("opening"),-1)

if __name__=="__main__":
    unittest.main(verbosity=2)
