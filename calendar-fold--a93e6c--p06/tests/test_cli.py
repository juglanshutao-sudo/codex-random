from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
import unittest
import sys

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return run([sys.executable, "-B", str(ROOT / "calendar_fold.py"), *map(str, args)],
               capture_output=True, text=True, cwd=ROOT)


class CommandTest(unittest.TestCase):
    def test_workflow(self):
        source = ROOT / "examples" / "autumn.json"
        audit = command("audit", source, "--view-zone", "Asia/Kathmandu", "--fold", "late")
        self.assertEqual(audit.returncode, 0, audit.stderr)
        self.assertIn("2 conflicts", audit.stdout)
        self.assertIn("05:30:00Z", audit.stdout)
        with TemporaryDirectory() as directory:
            for suffix in ("ics", "csv"):
                out = Path(directory) / ("instances." + suffix)
                self.assertEqual(command("export", source, out).returncode, 0)
                self.assertEqual(command("verify", source, out).returncode, 0)
                out.write_text(out.read_text().replace("London", "Xondon", 1))
                result = command("verify", source, out)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("title", result.stdout)

    def test_invalid_zone(self):
        result = command("audit", "examples/spring.json", "--view-zone", "Imaginary/Moon")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown IANA time zone", result.stderr)
