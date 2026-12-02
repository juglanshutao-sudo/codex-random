import copy
import json
import unittest

from cabinet import inspect_font
from releases import compare, curve_change
from test_cabinet import DATA, FIXTURE, ROOT, runcli


class ReleaseTests(unittest.TestCase):
    def test_historical_pair(self):
        old_path = ROOT / "fixtures/2.005/NotoSansArmenian-VF.ttf"
        result = runcli("compare", old_path, FIXTURE, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual((data["before_records"], data["after_records"]), (36, 9))
        self.assertEqual(data["location_counts"], dict(removed=27, added=0, relabeled=0, unchanged=9))
        self.assertEqual({c["coordinates"]["wdth"] for c in data["changed_locations"]}, {62.5,75,87.5})
        self.assertEqual([c["max_abs_drift"] for c in data["curves"]], [0,0])

    def test_interior_extremum_and_moved_default(self):
        axis = dict(tag="TEST", minimum=0, default=50, maximum=100, points=[])
        changed = dict(axis, points=[(-1,-1),(0,0),(.25,.75),(1,1)])
        metric = curve_change(axis, changed)
        self.assertEqual(metric["witness"], dict(design=62.5,before=.25,after=.75))
        self.assertEqual(metric["max_abs_drift"], .5)
        shifted = curve_change(axis, dict(axis, minimum=50, default=100))
        self.assertEqual(shifted["max_abs_drift"],1)

    def test_renames_axis_reordering_and_mismatches(self):
        old = inspect_font(DATA)
        new = copy.deepcopy(old)
        new["axes"].reverse()
        ident = new["instances"][1]["name_id"]
        for name in new["names"][ident]:
            name["text"] = "Early"
        delta = compare(old, new)
        self.assertEqual(delta["location_counts"]["relabeled"], 1)
        self.assertEqual(delta["changed_locations"][0]["after"], ["Early"])
        new["axes"].pop()
        delta = compare(old,new)
        self.assertFalse(delta["named_locations_comparable"])
        self.assertEqual(delta["removed_axes"], ["wght"])
        self.assertNotIn("location_counts", delta)
