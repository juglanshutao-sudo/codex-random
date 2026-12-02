import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(case):
    return subprocess.run([sys.executable, "-B", str(ROOT / "bench.py"), "-", "--json"],
                          input=json.dumps(case), capture_output=True, text=True)


def analyze(case):
    proc = run(case)
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return json.loads(proc.stdout)


def example(name):
    return json.loads((ROOT / "examples" / f"{name}.json").read_text())


class BenchTests(unittest.TestCase):
    def test_cycle_proved_by_full_state(self):
        result = analyze(example("residual"))
        self.assertEqual(result["tail"]["status"], "cycle")
        self.assertEqual(result["tail"]["period"], 2)
        self.assertEqual(result["tail"]["output_cycle_codes"], [-1, 1])
        self.assertEqual(result["trace"][-1]["sections"][0]["state_after"], [0, 0, 1, -1])
        self.assertAlmostEqual(result["sections"][0]["ideal"]["max_radius"], 0.82569390943)

    def test_rounding_negative_half_and_feedback_sign(self):
        case = example("residual")
        case.update(sos=[[1,0,0,2,0,0]], input_codes=[-5, -3, 3, 5])
        for mode, expected in [("nearest_even", [-2,-2,2,2]), ("toward_zero", [-2,-1,1,2]),
                               ("floor", [-3,-2,1,2])]:
            with self.subTest(mode=mode):
                result = analyze(dict(case, rounding=mode))
                self.assertEqual([r["output_code"] for r in result["trace"][:4]], expected)

    def test_output_clip_vs_wrap_and_rail(self):
        case = example("residual")
        case.update(sos=[[2,0,0,1,0,0]], state_format=[4,1], input_codes=[-4,6])
        case.pop("initial_state_codes")
        for mode, expected in [("saturate", 7), ("wrap", -4)]:
            result = analyze(dict(case, overflow=mode))
            self.assertEqual(result["trace"][1]["output_code"], expected)
            self.assertEqual(result["events"]["state_overflow"], [[1,0]])
            self.assertIn([0,0], result["events"]["rail"])

    def test_cascade_hidden_state_prevents_false_cycle(self):
        case = example("residual")
        case.update(sos=[[0,0,0,1,0.75,-0.0625],[0,0,0,1,0,0]],
                    initial_state_codes=[[0,0,1,-1],[0,0,0,0]])
        result = analyze(case)
        self.assertEqual(result["tail"]["period"], 2)
        self.assertEqual(result["tail"]["output_cycle_codes"], [0,0])
        self.assertFalse(result["tail"]["output_persists"])
        self.assertGreaterEqual(result["tail"]["start"], 2)

    def test_budget_and_silence(self):
        case = example("residual")
        self.assertEqual(analyze(dict(case, zero_budget=1))["tail"]["status"], "budget")
        self.assertEqual(analyze(dict(case, initial_state_codes=[[0]*4]))["tail"]["status"], "rest")

    def test_singular_unit_pole_and_exact_nyquist_zero(self):
        case = example("residual")
        singular = analyze(dict(case, sos=[[1,0,0,1,-1,0]]))
        self.assertFalse(singular["sections"][0]["quantized"]["strictly_stable"])
        self.assertIsNone(singular["response"][0]["ideal_gain"])
        fir = analyze(dict(case, sos=[[1,1,0,1,0,0]]))
        self.assertEqual(fir["response"][-1]["ideal_gain"], 0)

    def test_bad_input_is_actionable(self):
        for patch in [dict(sos=[[1,0,0,0,0,0]]), dict(input_codes=[128]),
                      dict(rounding="up"), dict(initial_state_codes=[[0,0,0,False]]),
                      dict(sos=[]), dict(response_intervals=0), dict(rogue=1)]:
            proc = run(dict(example("residual"), **patch))
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)

    def test_crossover_clips_second_section(self):
        result = analyze(example("crossover"))
        self.assertTrue(any(sec == 1 for _,sec in result["events"]["state_overflow"]))
        self.assertTrue(all(r["ideal"]["strictly_stable"] for r in result["sections"]))
        self.assertGreater(result["peak_gain_error"]["absolute"], 0)
