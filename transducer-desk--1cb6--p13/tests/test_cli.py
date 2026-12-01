import contextlib
import io
import json
from pathlib import Path
import unittest

from desk.__main__ import main


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class CLI(unittest.TestCase):
    def test_unary_depth_fails_fast(self):
        stderr = io.StringIO()
        with self.assertRaises(SystemExit) as ctx, contextlib.redirect_stderr(stderr):
            main(["verify", str(EXAMPLES / "kana.fst"), str(EXAMPLES / "keyer.fst"),
                  "--alphabet", "あ", "--depth", "15000"])
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("input characters", stderr.getvalue())

    def test_empty_alphabet_has_one_word(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            status = main(["verify", str(EXAMPLES / "kana.fst"), str(EXAMPLES / "keyer.fst"),
                           "--alphabet", "", "--depth", "999999999999999"])
        self.assertEqual(status, 0)
        self.assertEqual(json.loads(stdout.getvalue())["tested"], 1)
