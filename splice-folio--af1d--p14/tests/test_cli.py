from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import json

CLI = Path(__file__).resolve().parents[1] / "splice.py"


class CommandLine(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "a file #?.folio"

    def args(self, *parts):
        return [sys.executable, str(CLI), str(self.path), *map(str, parts)]

    def call(self, *parts, input=None, ok=True):
        process = subprocess.run(self.args(*parts), input=input, capture_output=True)
        self.assertEqual(process.returncode, 0 if ok else 2, process.stderr)
        if not ok:
            self.assertNotIn(b"Traceback", process.stderr)
        return process.stdout if ok else process.stderr

    def test_utf8_round_trip_and_clips(self):
        data = "票🌉e\u0301\x00\r\n\n".encode()
        self.call("init", "--file", "-", input=data)
        self.call("branch", "b", "r1")
        self.call("splice", "b", 1, 2, "--text", "夜🚊")
        self.call("graft", "main", 1, 2, "b", 1, 3)
        self.assertEqual(self.call("show", "r1"), data)
        self.assertEqual(self.call("show", "main"), data.replace("🌉".encode(),"夜🚊".encode()))
        clipped = [json.loads(line) for line in self.call("spans", "main", "--start", 2, "--end", 5).splitlines()]
        self.assertEqual([(p["start"],p["end"],p["origin"],p["source_start"],p["text"]) for p in clipped],
                         [(2,3,"r2",1,"🚊"),(3,5,"r1",2,"e\u0301")])
        self.assertEqual(json.loads(self.call("locate", "main", 5))["unicode"], "U+0000")
        self.assertEqual(self.call("show", "b", "--start", 3, "--end", 3), b"")
        self.assertEqual(json.loads(self.call("stats"))["chunks"], 2)

    def test_atomic_rejections_and_exclusive_init(self):
        self.call("init", "--text", "abc")
        before = self.call("log")
        for command in [("graft","main",0,0,"r1",4,4),("splice","main",2,1,"--text","x"),
                        ("branch","r2"),("branch","main"),("branch","side","r999"),
                        ("splice","main",0,1,"--text","x","--expect","r2"),
                        ("splice","r1",0,1,"--text","x"),("init",),("locate","main",3)]:
            self.call(*command, ok=False)
        self.call("splice", "main", 0, 0, "--file", "-", input=b"\xff", ok=False)
        self.assertEqual(self.call("log"), before)
        self.assertEqual(self.call("show"), b"abc")

    def test_concurrent_precondition_and_log_ancestry(self):
        self.call("init")
        self.call("branch", "other")
        self.call("splice", "other", 0, 0, "--text", "other")
        workers = [subprocess.Popen(self.args("splice","main",0,0,"--text",word,"--expect","r1"),
                                    stdout=subprocess.PIPE,stderr=subprocess.PIPE) for word in ("one","two")]
        for worker in workers:
            worker.communicate(timeout=10)
        self.assertEqual(sorted(p.returncode for p in workers), [0, 2])
        self.assertNotIn(b"other", self.call("log", "main"))
        self.assertIn(b"other", self.call("log"))
        self.assertEqual(json.loads(self.call("stats"))["revisions"], 3)

    def test_self_graft_and_rejoin(self):
        self.call("init", "--text", "ABCDE")
        self.call("splice", "main", 2, 2, "--text", "xx")
        self.call("splice", "main", 2, 4, "--text", "")
        pieces = self.call("spans").splitlines()
        self.assertEqual(len(pieces), 1)
        self.assertEqual(json.loads(pieces[0])["text"], "ABCDE")
        self.call("graft", "main", 1, 3, "main", 0, 4)
        self.assertEqual(self.call("show"), b"AABCDDE")
        self.call("splice", "main", 0, 7, "--text", "")
        self.assertEqual(self.call("show"), b"")
        self.assertEqual(self.call("spans"), b"")
