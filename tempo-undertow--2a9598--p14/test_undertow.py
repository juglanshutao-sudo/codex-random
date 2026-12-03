import copy
from dataclasses import asdict
import json
import math
from pathlib import Path
import tempfile
import unittest

import undertow as ut
from listening_score import chapter_caption

PARAMS = json.loads((ut.HERE/"score.json").read_text())

class EventClock(unittest.TestCase):
    def test_32_beat_grid_reaches_integer_cell_on_all_layers(self):
        for period in (6., 8.25, 12., 36.):
            for k in ut.LAYERS:
                rate = 32 * math.log(2) / period * 2**k
                count = rate * period / math.log(2)
                self.assertAlmostEqual(count, round(count/8)*8)
                self.assertEqual(ut.layer_gain(k+1),ut.layer_gain((k+1)+0.))
            hits = ut.score(PARAMS,period)
            self.assertEqual(len(hits),1864)
            self.assertEqual(hits[-1].second,9*period)
            self.assertTrue(all(h.second>=0 and -1<=h.pan<=1 for h in hits))

    def test_changing_response_moves_only_answer(self):
        original = PARAMS["chapters"][1]
        edited = copy.deepcopy(original)
        edited["responses"][0][0] = .125
        a = ut.clock_hits(2,0,original,12.,32)
        b = ut.clock_hits(2,0,edited,12.,32)
        self.assertEqual([asdict(h) for h in a if h.role!="answer"],
                         [asdict(h) for h in b if h.role!="answer"])
        self.assertNotEqual([h.second for h in a if h.role=="answer"],
                            [h.second for h in b if h.role=="answer"])

    def test_invalid_period_and_partial_cell_create_no_output(self):
        with tempfile.TemporaryDirectory() as temp:
            dest=Path(temp)/"should-not-exist"
            for t in (0.,5.99,36.01,float("inf"),float("nan")):
                with self.assertRaises(ValueError):
                    ut.render(PARAMS,t,dest)
            broken=copy.deepcopy(PARAMS)
            broken["beats_per_cycle"]=40
            with self.assertRaises(ValueError):
                ut.render(broken,12.,dest)
            self.assertFalse(dest.exists())

    def test_reviewer_edits_are_described_by_new_notes(self):
        first=copy.deepcopy(PARAMS["chapters"][0])
        third=copy.deepcopy(PARAMS["chapters"][2])
        first["pulse"]=[1,.1,.1,.1,1,.1,.1,.1]
        third["responses"]=[[.5,.65],[4.5,.65]]
        self.assertIn("木击重音 0、4 ",chapter_caption(first,[]))
        self.assertIn("籽响应答 0.5、4.5",chapter_caption(third,[]))
        third["responses"]=[]
        self.assertIn("籽响应答 无",chapter_caption(third,[]))

    def test_edges_and_centre_have_expected_gain(self):
        self.assertEqual(ut.layer_gain(-2),0)
        self.assertEqual(ut.layer_gain(2),0)
        self.assertEqual(ut.layer_gain(0),1)
        self.assertAlmostEqual(ut.layer_gain(-1),.5)
        self.assertAlmostEqual(ut.layer_gain(1),.5)

if __name__=="__main__":
    unittest.main()
