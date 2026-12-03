import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "spine.py"


def run(*args, data=None):
    return subprocess.run([sys.executable, str(CLI), *args], input=data,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class ReviewRegression(unittest.TestCase):
    def test_mixed_record_in_either_order(self):
        for row in ("4c\t*^", "*^\t4c", "!note\t4c", "4c\t!note", "4c\t*M4/4"):
            with self.subTest(row=row):
                sample = f"**kern\t**kern\n{row}\n*-\t*-\n".encode()
                result = run("extract", "-", "--root", "2", data=sample)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"line 2, column 2", result.stderr)

    def test_bom_pipe_matches_file(self):
        data = "**text\r\nbébé\r\n*-\r\n".encode("utf-8-sig")
        piped = run("trace", "-", data=data)
        with tempfile.TemporaryDirectory() as tmp:
            score = Path(tmp) / "bom.hum"
            score.write_bytes(data)
            direct = run("trace", str(score))
        self.assertEqual(direct.returncode, 0)
        self.assertEqual(piped.returncode, 0)
        self.assertEqual(piped.stdout, direct.stdout)

    def test_embedded_punctuation_is_data(self):
        data = b"**text\t**text\nhello!\tsome*text\n*-\t*-\n"
        self.assertEqual(run("trace", "-", data=data).returncode, 0)
