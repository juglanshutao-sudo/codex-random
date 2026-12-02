import json
from pathlib import Path
import subprocess
import sys
import unittest

from test_thunk import evaluate, fixture

class SourceAndProfileTests(unittest.TestCase):
    def test_newlines_keep_program_and_source_locations(self):
        text = "; discarded comment\n(letrec ((x 4)) (+ x x))"
        reference = evaluate(text)
        for sep in ("\r\n","\r"):
            run = evaluate(text.replace("\n",sep))
            self.assertEqual((run["result"],run["cells"]),(reference["result"],reference["cells"]))

    def test_profile_aggregates_dynamic_cells_without_needing_trace(self):
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("thunk.py")),
                                 "--profile","--json","--trace-limit","0","-e", fixture("diamond")],
                                capture_output=True, text=True, check=True)
        rows = json.loads(result.stdout)["profile"]
        leaf, = [r for r in rows if r["binder"]=="leaf"]
        self.assertEqual(leaf["need"]["evaluations"],1)
        self.assertEqual(leaf["name"]["evaluations"],4)
        self.assertEqual(leaf["extra_name_evaluations"],3)
