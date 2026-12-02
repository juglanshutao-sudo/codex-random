import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import kiln

CLI = Path(kiln.__file__)


def write_many(args):
    path, worker = args
    for i in range(12):
        kiln.append(path, [["set", f"{worker}-{i}", str(i)]])
        if i % 4 == 0:
            kiln.compact(path)


class ProcessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "log"

    def cli(self, *args, stdin="", code=0):
        p = subprocess.run([sys.executable, "-B", str(CLI), args[0], str(self.path), *args[1:]],
                           input=stdin, capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr)
        return json.loads(p.stdout or p.stderr)

    def test_concurrent_writers_with_replacements(self):
        with concurrent.futures.ProcessPoolExecutor(4) as pool:
            list(pool.map(write_many, [(self.path, w) for w in range(4)]))
        self.assertEqual(self.cli("inspect")["state"],
                         {f"{w}-{i}": str(i) for w in range(4) for i in range(12)})

    def test_cli_invalid_and_binary_damage(self):
        self.cli("append", "-", stdin='[["set","k","v"]]')
        original = self.path.read_bytes()
        for bad in ("{}", '[["del",""]]', '[["set","k",1]]', "invalid"):
            self.cli("append", "-", stdin=bad, code=2)
            self.assertEqual(self.path.read_bytes(), original)
        self.path.write_bytes(original[:-1])
        self.assertEqual(self.cli("inspect", code=3)["state"], {})
        self.cli("compact", code=2)
        self.cli("repair")
        self.assertEqual(self.cli("inspect")["state"], {})
        self.path.write_bytes(original[:-1] + bytes([original[-1] ^ 1]))
        self.assertEqual(self.cli("inspect", code=4)["valid_end"], 0)
        self.cli("repair", code=2)

    def test_compact_split_and_atomic_replace_failure(self):
        for key in ["a", "b", "c"]:
            kiln.append(self.path, [["set", key, "q" * 400000]])
        initial = self.path.read_bytes()
        with patch.object(os, "replace", side_effect=OSError("injected rename failure")):
            with self.assertRaises(OSError):
                kiln.compact(self.path)
        self.assertEqual(self.path.read_bytes(), initial)
        kiln.compact(self.path)
        r = kiln.inspect(self.path)
        self.assertEqual(len(r.boundaries), 2)
        self.assertEqual(r.state, {k: "q" * 400000 for k in "abc"})
        kiln.append(self.path, [["del", k] for k in "abc"])
        kiln.compact(self.path)
        self.assertEqual(self.path.read_bytes(), b"")
        self.assertEqual(kiln.append(self.path, [["set", "x", ""]])["transaction"], 1)
