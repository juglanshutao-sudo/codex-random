import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class Workflow(unittest.TestCase):
    def run_cli(self,*args, ok=True):
        p = subprocess.run([sys.executable, "-B", "cli.py", *map(str,args)], capture_output=True,text=True)
        self.assertEqual(p.returncode == 0, ok, p.stderr)
        return p

    def test_train_align_inspect_correct_score(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            self.run_cli("train","data/train.json","-o",d/"model")
            self.run_cli("align",d/"model","examples/review.en","examples/review.fr","-o",d/"result")
            self.assertIn("posterior",self.run_cli("review",d/"result").stdout)
            self.run_cli("align",d/"model","examples/review.en","examples/review.fr","--locks","examples/locks.json","-o",d/"corrected")
            scores=json.loads(self.run_cli("score",d/"corrected","data/dev.json","1SA-1").stdout)
            self.assertEqual(scores["correct"],16)
            self.run_cli("evaluate",d/"model","data/train.json",ok=False)
            self.assertIn("fixed_dp",self.run_cli("evaluate",d/"model","data/test.json").stdout)


if __name__ == "__main__":
    unittest.main()
