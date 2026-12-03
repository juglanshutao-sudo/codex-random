from copy import deepcopy
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from review import freeze


class ChoiceSheet(unittest.TestCase):
    def setUp(self):
        self.row = dict(uuid="abcd", field="file", old="/old/title.png", name="Card",
                        candidates=["/new/A/title.png", "/new/B/title.png"], select=None)
        self.sheet = {"format": 1, "choices": [deepcopy(self.row)]}
        self.current = {"abcd": self.row}

    def test_user_selection_commits_exact_candidate(self):
        self.sheet["choices"][0]["select"] = 2
        rules = freeze(self.sheet, self.current, None)
        self.assertEqual(rules["bindings"][0], {"uuid": "abcd", "field": "file",
                         "new": self.row["candidates"][1], "old": self.row["old"]})

    def test_unselected_out_of_range_and_stale_list(self):
        for choice in (None, False, 0, 3, -1, "1"):
            self.sheet["choices"][0]["select"] = choice
            with self.assertRaises(ValueError):
                freeze(self.sheet, self.current, None)
        self.sheet["choices"][0]["select"] = 1
        self.row["candidates"].reverse()
        with self.assertRaisesRegex(ValueError, "候选已变化"):
            freeze(self.sheet, self.current, None)

    def test_duplicate_and_missing_choices(self):
        self.sheet["choices"][0]["select"] = 1
        self.sheet["choices"] *= 2
        with self.assertRaisesRegex(ValueError, "重复"):
            freeze(self.sheet, self.current, None)
        self.sheet["choices"] = []
        with self.assertRaisesRegex(ValueError, "待确认源"):
            freeze(self.sheet, self.current, None)
