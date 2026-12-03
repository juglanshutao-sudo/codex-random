import unittest
import orbit


class Transition(unittest.TestCase):
    def test_woods_neary(self):
        state = (0, "011")
        expected = [(1, "11"), (2, "1010"), (0, "01011"), (1, "1011")]
        for next_state in expected:
            state = orbit.step(["00", "010", "11"], state)
            self.assertEqual(next_state, state)

    def test_distinct_phase_even_with_same_word(self):
        self.assertEqual((1, "1"), orbit.step(["1", ""], (0, "1")))
        self.assertEqual((0, ""), orbit.step(["1", ""], (1, "1")))

    def test_halt_has_no_successor(self):
        with self.assertRaises(ValueError):
            orbit.step(["1"], (0, ""))


if __name__ == "__main__":
    unittest.main()
