import json
import unittest
from well_datum import release_impact


class PublicationImpact(unittest.TestCase):
    def test_partitions_and_pending_warrants(self):
        base = dict(release="", well="W", new_datum="A", later_prospective_entry="")
        details = [dict(base, observation="B", status="affected", delta_m="-.213"),
                   dict(base, observation="C", status="unchanged", delta_m="0"),
                   dict(base, observation="D|E", status="review", delta_m="", later_prospective_entry="A4|A5"),
                   dict(base, observation="F", status="review", delta_m="", new_datum="")]
        rows = list(release_impact(details))
        self.assertEqual(len(rows), 2)
        self.assertEqual(sum(row["observations"] for row in rows), 4)
        self.assertEqual(rows[0]["max_abs_delta_m"], "")
        impact = rows[1]
        self.assertEqual((impact["affected"], impact["review"], impact["unchanged"]), (1,1,1))
        self.assertEqual(json.loads(impact["review_ids_json"]), ["D|E"])
        self.assertEqual((impact["max_abs_delta_m"],impact["with_future_warrants"]), ("0.213",1))
