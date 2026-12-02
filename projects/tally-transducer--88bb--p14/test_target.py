import unittest
from tally import decode
from test_decoder import machine, check_trace


class TargetTests(unittest.TestCase):
    def test_price_proposed_output_exposing_suppressed_alignment(self):
        m=machine([("s","f","ab","x",1),("s","f","ab","yz",3),
                   ("s","t","a","y",1),("t","f","b","z",2)])
        answer=decode(m,"ab",target="yz")
        self.assertEqual((answer["cost"],answer["unconstrained_cost"],answer["extra_cost"]),("3","1","2"))
        self.assertEqual((answer["paths"],answer["outputs"]),("multiple","one"))
        for choice in ("best","alternative"):
            check_trace(self,m,"ab",answer[choice])
            self.assertEqual(answer[choice]["output"],"yz")
            self.assertEqual(answer[choice]["steps"][-1]["output_span"][1],2)

    def test_pin_productive_cycle_and_conserve_unicode_offsets(self):
        m=machine([("s","q","x","X",1),("q","q","","🙂",0),("q","f","","!",0)])
        answer=decode(m,"x",target="X🙂🙂!")
        self.assertEqual((answer["paths"],answer["outputs"],answer["extra_cost"]),("one","one","0"))
        self.assertEqual([s["output_span"] for s in answer["best"]["steps"]],[[0,1],[1,2],[2,3],[3,4]])
        answer=decode(m,"x",target="")
        self.assertEqual((answer["status"],answer["unconstrained_cost"]),("no_match","1"))
        self.assertIsNone(decode(m,"?",target="X!")["unconstrained_cost"])

    def test_silent_cycles_survive_pinning(self):
        m=machine([("s","s","","",0),("s","f","","",0)])
        answer=decode(m,"",target="")
        self.assertEqual((answer["paths"],answer["outputs"],answer["extra_cost"]),("infinite","one","0"))
