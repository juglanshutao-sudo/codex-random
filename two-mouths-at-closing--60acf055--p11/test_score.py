import copy
import unittest
from rehearsal import ROOT, ScoreError, compile_score, load, part


class ScoreTest(unittest.TestCase):
    def setUp(self):
        self.book=load(ROOT/"score.json")

    def test_named_shared_beats(self):
        blocks=compile_score(self.book)
        self.assertEqual([b.events[-1].beat for b in blocks],[17,36,56,79,100,120])
        self.assertEqual([b.events[-1].text for b in blocks],
                         ["留一条缝。","脚跟着地。","别让纸滑。","水也有一道。","轻些卷。","到这儿了。"])

    def test_projected_parts_each_tile_the_clock_once(self):
        for variant in (False,True):
            blocks=compile_score(self.book,variant)
            for role in ["A","B"]:
                spans=[t for b in blocks for e in part(b,role) for t in range(e.beat,e.beat+e.n)]
                self.assertEqual(spans,list(range(1,125)))

    def test_shift_changes_who_introduces_water_without_moving_the_cue(self):
        orig,alt=(compile_score(self.book,v) for v in (False,True))
        def openings(b):
            return [min(e.beat for e in b.events if e.role==r and e.kind=="say") for r in ("A","B")]
        self.assertEqual(openings(orig[3]),[60,65])
        self.assertEqual(openings(alt[3]),[65,60])
        self.assertEqual(orig[3].events[-3:],alt[3].events[-3:])
        self.assertEqual(orig[:3]+orig[4:],alt[:3]+alt[4:])

    def test_pause_recomputed_after_edit(self):
        before=copy.deepcopy(self.book)
        self.book["scenes"][0]["A"][0]["lines"][0][0]+=4
        blocks=compile_score(self.book)
        self.assertEqual([(e.beat,e.n,e.role) for e in blocks[0].events if e.kind=="rest"],
                         [(1,4,"B"),(14,3,"B")])
        self.assertEqual(blocks[0].events[-1].beat,20)
        self.assertEqual(before["scenes"][0]["A"][0]["lines"][0][0],6)

    def test_bad_source_localizes_problem(self):
        cases=[
            (lambda b:b["scenes"][1]["B"][1].update(to="03"),"第2场 第2段 B.*错序"),
            (lambda b:b["scenes"][2]["A"][1].update(together="到这。"),"第3场 第2段.*冲突"),
            (lambda b:b["scenes"][0]["anchors"][0].update(call=""),"第1场 第1段.*提示词"),
            (lambda b:b["scenes"][0]["B"][1]["lines"][0].__setitem__(0,False),"第1场 第2段 B 第1行.*正整数"),
            (lambda b:b["variant"].update(anchor="99"),"变奏.*找不到"),
            (lambda b:b["variant"]["B"][0].__setitem__(1,"换行了"),"第2场 第2段 B.*改变了诗句"),
        ]
        for mutation,msg in cases:
            book=copy.deepcopy(self.book)
            mutation(book)
            with self.subTest(msg=msg), self.assertRaisesRegex(ScoreError,msg):
                compile_score(book,variant=True)


if __name__=="__main__":
    unittest.main()
