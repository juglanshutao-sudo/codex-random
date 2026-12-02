import unittest

from experiment import cases, paired_summary


class ExperimentTest(unittest.TestCase):
    def test_paired_design(self):
        samples = list(cases())
        self.assertEqual(len(samples), 192)
        for i in range(0, len(samples), 3):
            a, b, c = [s[4] for s in samples[i:i + 3]]
            for k in ("supply", "demand", "penalty"):
                self.assertEqual(a[k], b[k])
                self.assertEqual(b[k], c[k])
            for r, s, t in zip(a["routes"], b["routes"], c["routes"]):
                self.assertEqual(s[:3] + s[4:], t[:3] + t[4:])
                self.assertEqual((r[3], s[3] * 3), (0, t[3]))

    def test_constant_paired_effect(self):
        result = paired_summary([(100, 76), (50, 38)])
        self.assertEqual([round(x, 6) for x in result], [24, 24, 24])


if __name__ == "__main__":
    unittest.main()
