"""Real new-process CLI editing, persistence, replay, reduction and tamper demo."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import platform
import shlex
import shutil
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("choose a fresh output directory")
    args.output.mkdir(parents=True)
    commands = []
    with (args.output / "transcript.txt").open("w", encoding="utf-8") as transcript:
        def run(expected, *parts, machine=True):
            argv = [sys.executable, "-m", "window_courier", *map(str, parts)] + (["--json"] if machine else [])
            result = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True)
            record = {"argv": argv, "expected_exit": expected, "exit_code": result.returncode,
                      "stdout": result.stdout, "stderr": result.stderr}
            commands.append(record)
            transcript.write("$ " + shlex.join(argv) + f"\nexpected_exit={expected} actual_exit={result.returncode}\n")
            transcript.write(result.stdout + result.stderr + "\n")
            transcript.flush()
            (args.output / "commands.json").write_text(json.dumps(commands, indent=2) + "\n")
            assert result.returncode == expected, result.stdout + result.stderr
            return json.loads(result.stdout) if machine and result.stdout else None

        out = args.output
        run(3, "simulate", "examples/alias.bin", "-o", out / "original", "--identity", "seq-only",
            "--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1,
            "--timeout", 50, "--faults", "examples/reducer-data-noisy.json")
        exported = run(0, "witness-export", out / "original", "-o", out / "original-witness.json")
        run(0, "witness-edit", out / "original-witness.json", "-o", out / "edited-witness.json", "--disable", "d000002")
        run(0, "witness-run", out / "edited-witness.json", "-o", out / "edited-run")
        run(3, "replay", out / "edited-run", "-o", out / "edited-replay")
        run(3, "verify", out / "edited-run", "--source", "examples/alias.bin")
        reduced = run(0, "reduce", out / "edited-witness.json", "-o", out / "reduced", "--max-runs", 100)
        run(0, "verify-reduction", out / "reduced", "--witness", out / "edited-witness.json")
        run(0, "inspect", out / "reduced/best", "--event", "deliver", "--limit", 12, machine=False)
        run(0, "render", out / "original", "-o", out / "original.svg", "--limit", 14, machine=False)
        run(0, "render", out / "reduced/best", "-o", out / "reduced.svg", "--limit", 14, machine=False)
        run(3, "replay", out / "reduced/best", "-o", out / "best-replay")
        for budget in (0, 1, 2):
            run(5, "reduce", out / "edited-witness.json", "-o", out / f"budget-{budget}", "--max-runs", budget)
        run(5, "verify-reduction", out / "reduced", "--max-runs", 1)
        run(5, "verify-reduction", out / "reduced", "--max-runs", 0)
        disabled = [value for item in exported["selected"] for value in ("--disable", item)]
        run(0, "witness-edit", out / "original-witness.json", "-o", out / "clean-witness.json", *disabled)
        run(3, "witness-run", out / "clean-witness.json", "-o", out / "clean-run")
        run(0, "verify", out / "clean-run", "--source", "examples/alias.bin")
        run(3, "reduce", out / "clean-witness.json", "-o", out / "not-target")
        run(3, "verify-reduction", out / "not-target")
        spec = json.loads((out / "original-witness.json").read_text())
        for label in ("input", "config", "target"):
            bad = deepcopy(spec)
            if label == "input":
                bad["input_b64"] = "bm90LXNvdXJjZQ=="
            elif label == "config":
                bad["baseline"]["manifest"]["config"]["timeout"] += 1
            else:
                bad["target"]["failure_class"] = "length_shortfall"
            path = out / f"tampered-{label}.json"
            path.write_text(json.dumps(bad))
            run(2, "witness-run", path, "-o", out / f"rejected-{label}")
            assert not (out / f"rejected-{label}").exists()
        bad = deepcopy(spec)
        first = bad["baseline"]["decisions"][0]
        raw = bytearray.fromhex(first["wire_hex"])
        raw[12] ^= 1
        raw[-4:] = struct.pack("!I", zlib.crc32(raw[:-4]) & 0xffffffff)
        first["wire_hex"] = raw.hex()
        immutable = {key: value for key, value in bad.items() if key not in {"selected", "binding_sha256"}}
        bad["binding_sha256"] = hashlib.sha256(json.dumps(immutable, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
        (out / "tampered-wire.json").write_text(json.dumps(bad))
        run(4, "witness-run", out / "tampered-wire.json", "-o", out / "rejected-wire")
        assert not (out / "rejected-wire").exists()
        before = (out / "reduced/certificate.json").read_bytes()
        run(2, "reduce", out / "edited-witness.json", "-o", out / "reduced")
        assert (out / "reduced/certificate.json").read_bytes() == before
        run(2, "witness-edit", out / "original-witness.json", "-o", out / "edited-witness.json", "--disable", "d000001")
        shutil.copytree(out / "reduced", out / "forged-reduction")
        cert_path = out / "forged-reduction/certificate.json"
        forged = json.loads(cert_path.read_text())
        forged["evaluations"][1]["fingerprint"]["files"]["decisions.json"] = "0" * 64
        cert_path.write_text(json.dumps(forged, indent=2) + "\n")
        run(4, "verify-reduction", out / "forged-reduction")
        run(3, "simulate", "examples/alias.bin", "-o", out / "bounded-ack", "--identity", "seq-only",
            "--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1,
            "--timeout", 30, "--max-time", 50, "--faults", "examples/ack-alias.json")
        run(0, "witness-export", out / "bounded-ack", "-o", out / "bounded-witness.json")
        unknown = run(5, "reduce", out / "bounded-witness.json", "-o", out / "bounded-reduction")
        run(5, "verify-reduction", out / "bounded-reduction")
        # Tampering an unknown claim into a minimality claim is rejected, even
        # though all referenced bundle hashes are left internally consistent.
        shutil.copytree(out / "bounded-reduction", out / "forged-minimality")
        cert_path = out / "forged-minimality/certificate.json"
        forged = json.loads(cert_path.read_text())
        forged["status"], forged["reason"] = "one_minimal", None
        cert_path.write_text(json.dumps(forged, indent=2) + "\n")
        run(4, "verify-reduction", out / "forged-minimality")
    summary = {"ok": True, "cli_commands_executed": len(commands), "python": platform.python_version(),
               "platform": platform.platform(), "edited_reduction": reduced, "budget_boundary": unknown,
               "witness_binding_sha256": exported["binding_sha256"],
               "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "visual_output": ["original.svg", "reduced.svg"], "browser_tested": False}
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
