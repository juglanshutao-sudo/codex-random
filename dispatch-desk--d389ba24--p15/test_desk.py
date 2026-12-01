import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from desk import Router, evaluate, snapshot, tokens


class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(id="a",text="fee fee cash",label="billing"),
                   dict(id="b",text="card mail",label="shipping")]
        self.router=Router(self.rows)

    def test_manual_multinomial(self):
        # Four terms. P(fee|billing) = 3/7 and P(fee|shipping) = 1/6.
        p=self.router.predict(dict(id="q",text="fee fee"))
        self.assertAlmostEqual(p["margin_log_odds"],2*math.log(18/7))
        self.assertEqual(p["factors"][0]["winner_examples"],["a"])
        self.assertAlmostEqual(p["margin_log_odds"],p["prior_log_odds"]+
                               sum(x["log_odds"] for x in p["factors"]))

    def test_reject_unknown(self):
        self.assertEqual(self.router.predict(dict(id="x",text="保管"))["decision"],"review")
        self.assertEqual(tokens("ＡＣＣ账户4"),["acc","账","户","4"])

    def test_mixed_overlap(self):
        out=evaluate(self.router,[dict(id="overlap",text="CARD  MAIL!",label="shipping"),
                                  dict(id="ok",text="card card",label="shipping")])
        self.assertEqual(out["excluded_overlap"],["overlap"])
        self.assertEqual(out["counts"]["scored"],1)

    def test_cli_revision_and_partial_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            source=tmp/"train";model=tmp/"model";new=tmp/"revised"
            source.write_text("".join(json.dumps(r)+"\n" for r in self.rows))
            def cli(*a):
                return subprocess.run([sys.executable,str(Path(__file__).with_name("desk.py")),*a],
                                      capture_output=True,text=True)
            self.assertEqual(cli("train",source,model).returncode,0)
            rev=json.loads(model.read_text())["revision"]
            sample=dict(id="a",text="fee fee cash",label="shipping",reviewed_revision=rev)
            fresh=dict(id="c",text="fee other",label="billing",reviewed_revision=rev)
            source.write_text(json.dumps(fresh)+"\n"+json.dumps(sample)+"\n")
            self.assertEqual(cli("correct",model,source,new).returncode,0)
            fixed=json.loads(new.read_text())
            self.assertEqual(len(fixed["rows"]),3)
            self.assertEqual(fixed["history"][-1]["before"],"billing")
            self.assertNotEqual(fixed["revision"],rev)
            before=new.read_bytes()
            source.write_text(json.dumps(dict(fresh,reviewed_revision="stale")))
            self.assertEqual(cli("correct",model,source,new).returncode,2)
            self.assertEqual(new.read_bytes(),before)

    def test_model_digest_and_ids(self):
        version=snapshot(self.rows,[])["revision"]
        self.assertEqual(version,snapshot(self.rows,[])["revision"])
        self.assertNotEqual(version,snapshot(list(reversed(self.rows)),[])["revision"])


if __name__=="__main__":
    unittest.main()
