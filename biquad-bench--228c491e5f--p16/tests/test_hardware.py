import unittest
from test_bench import analyze, example, run


class HardwareTests(unittest.TestCase):
    def test_partial_sums_overflow_before_cancellation(self):
        case = dict(example("residual"), sos=[[1,-1,0,1,0,0]],
                    initial_state_codes=[[12,0,0,0]], input_codes=[12], zero_budget=0)
        wide = analyze(case)["trace"][0]
        self.assertEqual(wide["output_code"], 0)
        saturated = analyze(dict(case, accumulator_bits=8))
        first = saturated["trace"][0]["sections"][0]
        self.assertEqual((first["wide_sum"], first["accumulator"]), (0,-65))
        self.assertEqual(first["output_code"], -4)
        self.assertEqual(saturated["events"]["accumulator_overflow"], [[0,0,"b0"]])
        wrapped = analyze(dict(case, accumulator_bits=8, overflow="wrap"))
        self.assertEqual(wrapped["trace"][0]["output_code"], 0)
        self.assertEqual(wrapped["events"]["accumulator_overflow"], [[0,0,"b0"],[0,0,"b1"]])

    def test_linear_tracks_agree_for_exact_coefficients(self):
        result = analyze(example("residual"))
        self.assertEqual([row["ideal_output_real"] for row in result["trace"]],
                         [row["quantized_linear_output_real"] for row in result["trace"]])
        self.assertNotEqual(result["trace"][0]["output_real"], result["trace"][0]["ideal_output_real"])

    def test_complete_small_state_partition(self):
        case = dict(example("residual"), state_format=[3,2])
        proc = run(dict(case,census=True))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        census = analyze(dict(case,census=True))["census"]
        self.assertEqual(sum(row["basin_size"] for row in census["orbits"]), 64)
        self.assertEqual(census["num_histories"], 64)
        found = {tuple(tuple(pair) for pair in r["cycle_y_codes"]): r for r in census["orbits"]}
        self.assertIn(((-1,1),(1,-1)), found)
        self.assertIn(((0,0),), found)
        self.assertGreater(census["longest_transient"], 0)

    def test_census_requires_single_small_section(self):
        for patch in [dict(state_format=[9,7]),dict(sos=[[1,0,0,1,0,0]]*2),
                      dict(census=1),dict(accumulator_bits=1),dict(accumulator_bits=90)]:
            proc = run(dict(example("residual"), **dict({"census": True}, **patch)))
            self.assertEqual(proc.returncode, 2)
