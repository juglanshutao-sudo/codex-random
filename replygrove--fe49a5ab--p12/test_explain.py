import json
from pathlib import Path
import subprocess
import sys
import unittest

class Explanation(unittest.TestCase):
    def test_path_reports_competing_claims_and_original_positions(self):
        result=subprocess.run([sys.executable,"-B","replygrove.py","examples/field-notes.mbox",
                               "--explain","<leaf@field.invalid>","--format","json"],
                              text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        obj=json.loads(result.stdout)
        self.assertEqual([n["key"] for n in obj["ancestry"]],
                         ["<leaf@field.invalid>","<branch@field.invalid>","<alternate@field.invalid>"])
        self.assertEqual(obj["ancestry"][0]["accepted"][0]["ordinal"],1)
        self.assertEqual(obj["ancestry"][0]["accepted"][0]["offset"],0)
        self.assertTrue(any(i["kind"]=="conflicting-parent" for i in obj["issues"]))
