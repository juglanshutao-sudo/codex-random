import unittest

from lineage import Problem, principal


def amplified(tail):
    lines = ["let f = fun a -> (a,a) in", "let g0 = fun x -> x in"]
    for k in range(1, 15):
        lines.append(f"let g{k} = fun x -> f (g{k-1} x) in")
    return "\n".join([*lines, tail])


class Limits(unittest.TestCase):
    def test_rendering_limit_locates_result(self):
        source = amplified("g14")
        with self.assertRaises(Problem) as raised:
            principal(source)
        problem = raised.exception
        self.assertEqual(problem.code, "render-limit")
        self.assertIn("8192", str(problem))
        self.assertEqual((problem.start, problem.end), (len(source) - 3, len(source)))

    def test_large_type_in_error_does_not_mask_mismatch(self):
        source = amplified("succ (g14 1)")
        with self.assertRaises(Problem) as raised:
            principal(source)
        self.assertEqual(raised.exception.code, "type-mismatch")
        self.assertEqual(source[raised.exception.start:raised.exception.end], "g14 1")
        self.assertIn("abbreviated", str(raised.exception))

    def test_parser_depth_is_distinct(self):
        source = "(" * 1200 + "1" + ")" * 1200
        with self.assertRaises(Problem) as raised:
            principal(source)
        self.assertEqual(raised.exception.code, "parse-limit")
        self.assertGreater(raised.exception.start, 0)
