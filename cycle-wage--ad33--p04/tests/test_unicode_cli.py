"""Read every CLI result as strict UTF-8 and retain the exact escaped ID."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class UnicodeExchange(unittest.TestCase):
    def test_solve_verify_and_error_streams(self):
        cases = (("high", "\ud800"), ("low", "\udc00"),
                 ("surrogateescape-byte", "\udc80"), ("emoji", "🌍"))
        with tempfile.TemporaryDirectory(dir=ROOT) as scratch:
            tmp = Path(scratch)
            graph, cert = tmp / "graph.json", tmp / "certificate.json"
            for name, edge_id in cases:
                for encoding in (None, "utf-16"):
                    with self.subTest(id=name, stdio=encoding or "default"):
                        env = os.environ.copy()
                        if encoding is None:
                            env.pop("PYTHONIOENCODING", None)
                        else:
                            env["PYTHONIOENCODING"] = encoding

                        def cli(script, *args):
                            return subprocess.run([sys.executable, "-B", ROOT / script, *args],
                                                  cwd=tmp, capture_output=True, env=env, timeout=10)

                        payload = {"n": 1, "edges": [{"id": edge_id, "u": 0, "v": 0, "w": -4}]}
                        # Valid emoji enters as literal UTF-8; lone units enter as JSON escapes.
                        graph.write_text(json.dumps(payload, ensure_ascii=name != "emoji"), encoding="utf8")
                        solved = cli("solve.py", graph, "--stats")
                        self.assertEqual(solved.returncode, 0, solved.stderr)
                        self.assertIn("bf_scans", json.loads(solved.stderr.decode("utf-8")))
                        data = json.loads(solved.stdout.decode("utf-8"))
                        self.assertEqual(data["cycle"], [edge_id])
                        self.assertEqual(data["slack"], {edge_id: 0})
                        cert.write_bytes(solved.stdout)
                        checked = cli("verify.py", graph, cert)
                        self.assertEqual(checked.returncode, 0, checked.stderr)
                        verified = json.loads(checked.stdout.decode("utf-8"))
                        self.assertTrue(verified["valid"])
                        self.assertEqual(verified["mean"], [-4, 1])
                        key = json.dumps(edge_id)
                        cert.write_text('{' + key + ':0,' + key + ':1}', encoding="ascii")
                        bad = cli("verify.py", graph, cert)
                        self.assertEqual(bad.returncode, 1)
                        self.assertEqual(bad.stdout, b"")
                        error = json.loads(bad.stderr.decode("utf-8"))
                        self.assertFalse(error["valid"])
                        self.assertIn(edge_id, error["error"])


if __name__ == "__main__":
    unittest.main()
