from pathlib import Path
import subprocess
import sys
import unittest

class ChoiceSurvey(unittest.TestCase):
    def test_piped_lesson_contains_distinct_alternatives_and_no_prompt_wrap(self):
        result=subprocess.run([sys.executable,str(Path(__file__).with_name("game.py")),"--plain"],
                              input="survey\nhint\nquit\n",text=True,capture_output=True,check=True)
        self.assertIn("1: restore in 1 beat",result.stdout)
        self.assertIn("wait:",result.stdout)
        self.assertIn("(1 beat to restore)",result.stdout)
        self.assertNotIn("field>",result.stdout)
