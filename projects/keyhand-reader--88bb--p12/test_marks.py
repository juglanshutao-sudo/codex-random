import io
import math
import unittest


class HandTraceTests(unittest.TestCase):
    def test_observed_only_classifier_uses_press_length_and_button_count(self):
        from press_study import classify, train_marks
        rows = [("A", [102, 430]), ("T", [489]), ("E", [101])]
        model = train_marks(rows)
        result = classify(model, [106, 450], ["A", "N", "E"])
        self.assertEqual(result["choices"][0]["text"], "A")
        self.assertEqual(len(result["choices"]), 2)
        self.assertEqual([s["class"] for s in result["presses"]], ["dot", "dash"])
        self.assertEqual(model["dash"]["n"], 2)

    def test_parse_microseconds_preserves_real_gaps_as_missing(self):
        from press_study import read_rows
        self.assertEqual(read_rows(io.StringIO("101536,658230,0,0,A  \r\n")),
                         [("A", [101.536, 658.23])])
        for row in ["1,2,0,3,A", "0,0,0,0,E", "4,3,0,0,E", "1,nan,0,0,A"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                read_rows(io.StringIO(row))
