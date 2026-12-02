import copy
import subprocess
import sys
import unittest
from pathlib import Path

from pickup import after_join, locate, resume
from rehearsal import ROOT, ScoreError, compile_score, load, part


class PickupTest(unittest.TestCase):
    def setUp(self):
        self.book=load(ROOT/"score.json")

    def test_each_role_resumes_at_each_cue_with_the_original_printed_beats(self):
        for variant in (False,True):
            blocks=compile_score(self.book,variant)
            for block in blocks:
                for role in ("A","B"):
                    with self.subTest(variant=variant,role=role,call=block.anchor["call"]):
                        found=locate(blocks,heard=block.anchor["call"].replace("。","！"))
                        self.assertIs(found,locate(blocks,number=block.anchor["id"]))
                        run=list(resume(blocks,found,role,through=True))
                        expected=[e for b in blocks for e in part(b,role) if e.beat>=found.events[-3].beat]
                        self.assertEqual([e for _,e in run],expected)
                        self.assertEqual(run[0][0],1)
                        self.assertEqual(run[-1][1].beat+run[-1][1].n,125)
                        for (local,e),(following,_) in zip(run,run[1:]):
                            self.assertEqual(local+e.n,following)

    def test_third_cue_followthrough_depends_on_version_and_sixth_ends(self):
        for variant in (False,True):
            blocks=compile_score(self.book,variant)
            nxt=after_join(blocks,locate(blocks,heard=" 摁住 "), "B")
            self.assertEqual(nxt.beat,60)
            self.assertEqual(nxt.kind,"say" if variant else "rest")
            self.assertIsNone(after_join(blocks,blocks[-1],"A"))

    def test_ambiguous_and_unheard_cues_do_not_guess(self):
        book=copy.deepcopy(self.book)
        book["scenes"][2]["anchors"][1]["call"]=" 慢点！"
        blocks=compile_score(book)
        with self.assertRaisesRegex(ScoreError,"01、06"):
            locate(blocks,heard="慢点")
        for term in ("", "慢", "摁错"):
            with self.subTest(term=term),self.assertRaisesRegex(ScoreError,"没有找到"):
                locate(blocks,heard=term)
        self.assertEqual(locate(blocks,number="6").anchor["id"],"06")

    def test_drill_retries_wrong_answer_and_reports_interruption(self):
        args=[sys.executable,"-B",str(ROOT/"pickup.py"),"--role","A","--drill","--seed","1"]
        r=subprocess.run(args,input="错\n?\n",text=True,capture_output=True)
        self.assertEqual(r.returncode,1)
        self.assertIn("再试同一句",r.stdout)
        self.assertIn("尚有提示未接回",r.stderr)


if __name__=="__main__":
    unittest.main()
