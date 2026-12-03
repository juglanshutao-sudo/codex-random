import unittest
from stage import Stage, ScriptError
from test_stage import read
from cut_audit import audit


class CutChecks(unittest.TestCase):
    def test_all_small(self):
        data = audit()
        self.assertEqual(data["two_world_checks"], 2048)
        self.assertEqual(len(data["bell_cases"]),32)
        self.assertEqual(set(data["by_result"]), {"minimum_cut", "impossible", "baseline_hidden","baseline_dishonest"})

    def test_bell(self):
        stage = Stage(read("bell-signoff"))
        result = stage.min_cut()
        self.assertEqual(result["omitted"],["east","repeat-east","sign"])
        self.assertEqual(result["levels"][1],dict(cost=2,dishonest=2,revealed=8,hidden=0))
        e = result["edited_goal"]
        self.assertEqual((e["at"],e["witness"]["at"]),("双线通","东线断"))
        self.assertFalse(e["witness"]["value"])
        self.assertEqual(stage.min_cut(["sign"])["checked"],15)
        self.assertEqual(stage.min_cut(["sign"],15)["status"],"impossible")
        self.assertEqual(stage.min_cut(["sign"],14)["status"],"budget")
        self.assertEqual(stage.min_cut(budget=1)["status"],"budget")
        with self.assertRaises(ScriptError):
            stage.min_cut(["unknown"])

    def test_input_bounds(self):
        obj = read("bell-signoff")
        obj["rounds"] = [{"name":"轮", "lines":[dict(id=str(i), text="东线正常", says="东线正常")
                                             for i in range(17)]}]
        with self.assertRaises(ScriptError):
            Stage(obj).min_cut()
        self.assertEqual(Stage(obj).min_cut(["0"])["status"],"baseline_hidden")

if __name__ == "__main__":
    unittest.main()
