import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class CliWorkflowTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "window_courier", *map(str, args)], cwd=ROOT, text=True, capture_output=True)

    def test_real_file_simulate_reopen_verify_replay_inspect_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            original = bytes(range(256)) * 2 + b"\x00end\xff"
            (base / "original.bin").write_bytes(original)
            run = self.run_cli("simulate", base / "original.bin", "-o", base / "run", "--seq-bits", 2, "--window", 2, "--chunk-size", 13, "--data-loss", .2, "--ack-loss", .3, "--duplicate", .3, "--json")
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertTrue(json.loads(run.stdout)["oracle"]["ok"])
            self.assertEqual((base / "run/recovered.bin").read_bytes(), original)
            checked = self.run_cli("verify", base / "run", "--source", base / "original.bin", "--json")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            replay = self.run_cli("replay", base / "run", "-o", base / "replay", "--json")
            self.assertEqual(replay.returncode, 0, replay.stderr)
            self.assertTrue(json.loads(replay.stdout)["replay_identical"])
            self.assertEqual((base / "run/events.jsonl").read_bytes(), (base / "replay/events.jsonl").read_bytes())
            inspect = self.run_cli("inspect", base / "run", "--event", "deliver", "--limit", 3, "--json")
            self.assertEqual(len(json.loads(inspect.stdout)["events"]), 3)
            render = self.run_cli("render", base / "run", "-o", base / "timeline.svg", "--limit", 10)
            self.assertEqual(render.returncode, 0, render.stderr)
            self.assertIn("<svg", (base / "timeline.svg").read_text())

    def test_existing_output_and_invalid_window_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "in.bin").write_bytes(b"data")
            (base / "existing").mkdir()
            (base / "existing/keep").write_bytes(b"preserve")
            for extras in ([], ["--seq-bits", 2, "--window", 3]):
                result = self.run_cli("simulate", base / "in.bin", "-o", base / "existing", *extras)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
            invalid = self.run_cli("simulate", base, "-o", base / "new")
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("regular byte file", invalid.stderr)
            self.assertEqual((base / "existing/keep").read_bytes(), b"preserve")

    def test_failure_bundle_is_saved_and_independently_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "in.bin").write_bytes(bytes(range(12)))
            result = self.run_cli("simulate", base / "in.bin", "-o", base / "bad", "--identity", "seq-only", "--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1, "--timeout", 50, "--faults", ROOT / "examples/wrap-alias.json", "--json")
            self.assertEqual(result.returncode, 3, result.stderr)
            self.assertEqual(json.loads(result.stdout)["oracle"]["first_mismatch"], 4)
            self.assertEqual(self.run_cli("verify", base / "bad", "--json").returncode, 3)
            replay = self.run_cli("replay", base / "bad", "-o", base / "bad-replay", "--json")
            self.assertEqual(replay.returncode, 3, replay.stderr)
            self.assertTrue(json.loads(replay.stdout)["replay_identical"])

    def test_tampered_bundle_blocks_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "in.bin").write_bytes(b"test")
            first = self.run_cli("simulate", base / "in.bin", "-o", base / "run")
            self.assertEqual(first.returncode, 0, first.stderr)
            (base / "run/recovered.bin").write_bytes(b"nope")
            replay = self.run_cli("replay", base / "run", "-o", base / "out")
            self.assertEqual(replay.returncode, 4)
            self.assertIn("checksum mismatch", replay.stderr)
            self.assertFalse((base / "out").exists())


if __name__ == "__main__":
    unittest.main()
