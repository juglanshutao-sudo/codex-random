import unittest

from score import read_score
from score_view import EDITION, score_data, script


class ListeningEdition(unittest.TestCase):
    def test_published_cues_reproduce_the_current_event_score(self):
        csv = EDITION / "811.csv"
        self.assertEqual((EDITION/"811.js").read_text(encoding="utf-8"), script(csv))
        strikes = score_data(csv)["strikes"]
        self.assertEqual([row[0] for row in strikes], [e.sec for e in read_score(csv)])
        self.assertEqual(len(strikes), 220)

    def test_guide_follows_the_opening_and_transposed_final_answer(self):
        data = score_data(EDITION / "811.csv")
        strikes = data["strikes"]
        opening = [note[2] for note in strikes if note[4] == "unanswered"]
        closing = [(note[0], note[1], note[2]) for note in strikes if note[4] == "completed"]
        self.assertEqual(opening, ["D4", "A4", "F4", "E4"])
        self.assertEqual(closing, [(220, "Cobalt", "G3"), (222.25, "Cobalt", "D4"),
                                   (223, "Cobalt", "B♭3"), (226, "Cobalt", "A3"),
                                   (229, "Cobalt", "G3")])
        self.assertEqual([s[0] for s in data["sections"]], [0,72,168])
