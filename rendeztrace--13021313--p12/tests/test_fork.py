import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from evidence.v0 import schedules
from language import parse
from replay import replay

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return subprocess.run([sys.executable, "rendeztrace.py", *args], cwd=ROOT, capture_output=True, text=True)


class ForkTests(unittest.TestCase):
    def test_decisive_partners_after_setup_skip_independent_handshake(self):
        path = "examples/pressroom.rv"
        program = parse((ROOT / path).read_text())
        result = command("fork", path, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        fork = report["fork"]
        self.assertEqual(report["program"], program.digest())
        self.assertEqual(fork["pc"], [1, 1, 0, 0, 0, 0])
        self.assertEqual(fork["prefix"], [{"send": "Editor", "receive": "Dispatch", "channel": "open"}])
        for kind, witness in fork["branches"].items():
            replay(program, witness)
            self.assertEqual(witness["events"][:1], fork["prefix"])
            deciding = witness["events"][1]
            self.assertEqual(deciding["send"], "Dispatch")
            self.assertEqual(deciding["receive"], "Display" if kind == "deadlock" else "Worker")
            # Enumerate EVERY schedule after this choice; each must have the displayed outcome.
            pos = list(fork["pc"])
            for side in ("send", "receive"):
                pos[program.names.index(deciding[side])] += 1
            remainder = [ops[i:] for ops, i in zip(program.code, pos)]
            histories = list(schedules(remainder))
            self.assertEqual({k for k, _ in histories}, {kind})
            self.assertEqual(len(witness["events"])-2, min(len(h) for _, h in histories))

    def test_absent_and_unknown(self):
        for path, limit, code, status in [("diamond.rv", 100, 1, "absent"),
                                          ("dispatch.rv", 3, 3, "unknown"),
                                          ("dispatch.rv", 5, 0, "found"),
                                          ("pressroom.rv", 1, 3, "unknown")]:
            result = command("fork", "examples/" + path, "--json", "--limit", str(limit))
            self.assertEqual(result.returncode, code, result.stderr)
            self.assertEqual(json.loads(result.stdout)["status"], status)

    def test_exports_are_cli_replayable(self):
        output = command("fork", "examples/dispatch.rv", "--json")
        self.assertEqual(output.returncode, 0, output.stderr)
        with tempfile.TemporaryDirectory() as temp:
            witness = Path(temp) / "cert.json"
            for kind, cert in json.loads(output.stdout)["fork"]["branches"].items():
                witness.write_text(json.dumps(cert))
                result = command("replay", "examples/dispatch.rv", witness)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(kind, result.stdout)
        text = command("fork", "examples/pressroom.rv").stdout
        self.assertIn("shared prefix", text)
        self.assertIn("Display on job", text)
