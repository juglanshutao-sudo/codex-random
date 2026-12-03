import copy
import hashlib
import io
import json
from pathlib import Path
from contextlib import redirect_stdout
import tempfile
import unittest

import numpy as np
from scatter import arrivals,deposit
from render import load_scores,actors,posts,SCORES,render,publish,validate


class FenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pieces=load_scores(SCORES)

    def test_two_leg_fixture(self):
        direct,echo=arrivals((0,0),(6,0),[(3,4)])
        self.assertAlmostEqual(direct[0],6/343)
        self.assertAlmostEqual(echo[0][0],10/343)

    def test_fractional_arrival(self):
        result=np.zeros(6)
        deposit(result,np.array([2.0]),2.375,1)
        np.testing.assert_array_equal(result,[0,0,1.25,.75,0,0])

    def test_interpolation_and_fixed_ears(self):
        source,ears=actors(self.pieces[0],11.5)
        np.testing.assert_allclose(source,(-2,1.95))
        np.testing.assert_allclose(ears,[(-2.09,3.15),(-1.91,3.15)])

    def test_pcm_superposition_and_headroom(self):
        for p in self.pieces:
            tracks=dict(render(p))
            error=tracks["mix"].astype(int)-tracks["direct"]-tracks["returns"]
            self.assertLessEqual(abs(error).max(),1)
            self.assertLessEqual(np.abs(tracks["mix"]).max(),27200)

    def test_route_validation(self):
        invalid=copy.deepcopy(self.pieces[0])
        invalid["path"][1][0]=0
        with self.assertRaisesRegex(ValueError,"strictly increasing"):
            validate(invalid)

    def test_edited_score_roundtrip_and_no_clobber(self):
        old=self.pieces[0]
        p=copy.deepcopy(old)
        p["rows"][0][2]=.60
        p["hits"]=p["hits"][:2]
        with tempfile.TemporaryDirectory() as temp,redirect_stdout(io.StringIO()):
            root=Path(temp)
            score=root/"alternate.json"
            score.write_text(json.dumps(p))
            [edited]=load_scores(score)
            self.assertEqual(posts(edited)[1][0],-13.4)
            publish([edited],root/"one","wav")
            publish(load_scores(score),root/"two","wav")
            one=root/"one"/(p["slug"]+".wav")
            two=root/"two"/one.name
            self.assertEqual(hashlib.sha256(one.read_bytes()).digest(),hashlib.sha256(two.read_bytes()).digest())
            with self.assertRaisesRegex(ValueError,"output exists"):
                publish([p],root/"one","wav")
            p["hits"]=[(22.999,"heel",.9)]
            with self.assertRaisesRegex(ValueError,"outside the movement"):
                publish([edited,p],root/"failed","wav")
            self.assertFalse((root/"failed").exists())
            self.assertFalse(list(root.glob(".fence-*")))


if __name__=="__main__":
    unittest.main()
