import math
import unittest

import keyhand as kh


def record(id_, text, durations):
    return {"id": id_, "text": text, "ms": durations}


CAL = [record("alpha", "EA T", [70, 265, 72, 90, 125, 480, 131]),
       record("bravo", "TE A", [128, 270, 68, 500, 71, 93, 123])]


class TimingTests(unittest.TestCase):
    def test_transcription_aligns_every_press_and_release(self):
        self.assertEqual(kh.labels("EA T"),
                         ["dot", "letter", "dot", "inner", "dash", "word", "dash"])

    def test_training_changes_ranking_for_short_dashes(self):
        model = kh.fit(CAL)
        learned = kh.decode(model, [124], ["E", "T"])
        fixed = kh.decode(kh.fixed(90), [124], ["E", "T"])
        self.assertEqual(learned["choices"][0]["text"], "T")
        self.assertEqual(fixed["choices"][0]["text"], "E")
        self.assertEqual(model["classes"]["dash"]["n"], 4)

    def test_reports_probability_over_all_complete_paths_and_segment_attribution(self):
        model = kh.fixed(100)
        result = kh.decode(model, [math.sqrt(30000)], ["E", "T"], top=1)
        self.assertAlmostEqual(result["choices"][0]["share"], 0.5)
        self.assertAlmostEqual(result["other_share"], 0.5)
        self.assertEqual(result["segments"][0]["index"], 0)

    def test_word_segmentation_includes_branches_and_empty_result(self):
        model = kh.fixed(100)
        result = kh.decode(model, [100, 700, 300], ["E", "T", "A"], top=6)
        self.assertEqual(result["choices"][0]["text"], "E T")
        self.assertEqual(result["segments"][1]["class"], "word")
        self.assertEqual(result["compatible_phrases"], 5)
        self.assertEqual(len(result["choices"]), 5)
        self.assertEqual(kh.decode(model, [97], ["A"])["status"], "no_match")

    def test_validates_training_and_missing_emission_classes(self):
        for samples in [[record("x", "A", [70])], CAL + [CAL[0]],
                        [record("x", "E", [67])]]:
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                kh.fit(samples)

    def test_invalid_durations_rejected(self):
        for values in [[-1], [True], [math.nan], [100, 77], [], [math.inf]]:
            with self.subTest(values=values), self.assertRaises(ValueError):
                kh.decode(kh.fixed(100), values, ["E"])

    def test_single_vocabulary_candidate_always_requires_confirmation(self):
        result = kh.decode(kh.fixed(100), [100], ["E"])
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["compatible_phrases"], 1)

    def test_dictionary_can_be_confident_but_trace_unlikely(self):
        result = kh.decode(kh.fixed(100), [3000], ["E"])
        self.assertEqual(result["choices"][0]["share"], 1)
        self.assertEqual(result["status"], "review")
        self.assertTrue(result["warnings"])


if __name__ == "__main__":
    unittest.main()
