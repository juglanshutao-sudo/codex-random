import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from gcc_cfg import convert

ROOT = Path(__file__).resolve().parents[1]


class CompilerTests(unittest.TestCase):
    def test_published_query(self):
        run = subprocess.check_output([sys.executable, ROOT / "exit_witness.py", "explain",
                                       ROOT / "examples/poll-gcc.json", "bb4", "bb7"], text=True)
        self.assertEqual(json.loads(run), json.loads((ROOT / "evidence/why-poll.json").read_text()))

    @unittest.skipUnless(shutil.which("gcc") and shutil.which("dot"), "optional GCC and Graphviz")
    def test_compiler_edge_import(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            code = (ROOT / "examples/poll.c").read_text() + "\nint other(void) { return 16; }\n"
            (work / "input.c").write_text(code)
            subprocess.run(["gcc", "-O0", "-fdump-tree-cfg-graph=out.cfg", "-c", "input.c"],
                           cwd=work, check=True, capture_output=True)
            raw = subprocess.check_output(["dot", "-Tdot_json", "out.cfg.dot"], cwd=work,
                                          stderr=subprocess.PIPE)
            dump = json.loads(raw)
            run = subprocess.run([sys.executable, ROOT / "gcc_cfg.py", "-", "poll_register"],
                                 input=raw, capture_output=True, check=True)
            graph = json.loads(run.stdout)
            # Independent check: GCC's plain text successor table shares no Graphviz parsing code.
            section = (work / "out.cfg").read_text().split(";; Function other")[0]
            expected = set()
            for n, children in re.findall(r";; (\d+) succs \{([^}]*)\}", section):
                for c in children.split():
                    expected.add(("bb" + n, "EXIT" if c == "1" else "bb" + c))
            actual = {(n, c) for n, children in graph["blocks"].items() if n != "ENTRY"
                      for c in children}
            self.assertTrue(expected)
            self.assertEqual(expected, actual)
            self.assertEqual(len(graph["blocks"]["ENTRY"]), 1)
            self.assertNotIn("EXIT", graph["blocks"]["ENTRY"])
            other = convert(dump, "other")
            self.assertLess(len(other["blocks"]), len(graph["blocks"]))
            with self.assertRaises(ValueError):
                convert(dump, "missing_function")
            cluster = next(o for o in dump["objects"] if o["name"] == "cluster_poll_register")
            pseudo = {o.get("label"): o["_gvid"] for o in dump["objects"] if o["_gvid"] in cluster["nodes"]}
            dump["edges"].append({"tail": pseudo["ENTRY"], "head": pseudo["EXIT"],
                                  "style": "dotted", "weight": "0"})
            self.assertEqual(convert(dump, "poll_register"), graph)


if __name__ == "__main__":
    unittest.main()
