import unittest
from cf_seams import group_report, Sample

class Budget(unittest.TestCase):
    def test_union_and_excess_differ_for_triple_overlap(self):
        intervals=[(0,5),(1,4),(2,3),(8,10)]
        samples=[Sample(("a",i),a,(a,b),a,[a,b]) for i,(a,b) in enumerate(intervals)]
        result=group_report("proleptic_gregorian",samples,None)["interval_budget"]
        self.assertEqual(result,dict(envelope_us=10,gap_us=3,union_us=7,overlap_us=3,
                                    redundant_row_us=4,by_source_count_us={0:3,1:4,2:2,3:1}))
    def test_point_only_has_no_inferred_duration(self):
        self.assertIsNone(group_report("standard",[Sample(("a",0),1,None,1,None)],None)["interval_budget"])
