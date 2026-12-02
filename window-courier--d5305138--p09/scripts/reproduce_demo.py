"""Fresh complete CLI evidence, including both stale DATA and ACK failures."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="new evidence directory")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error("output exists; choose a fresh directory")
    output.mkdir(parents=True)
    transcript, summaries = [], {}
    count = 0

    def command(name, arguments, expected=0):
        nonlocal count
        argv = [sys.executable, "-m", "window_courier", *map(str, arguments)]
        completed = subprocess.run(argv, cwd=ROOT, text=True, capture_output=True)
        count += 1
        transcript.extend(["$ "+shlex.join(argv), completed.stdout, completed.stderr,
                           f"exit={completed.returncode} expected={expected}\n"])
        (output/"transcript.txt").write_text("\n".join(transcript), encoding="utf-8")
        if completed.returncode != expected:
            raise RuntimeError(f"{name}: unexpected exit {completed.returncode}: {completed.stderr}")
        if "--json" in arguments:
            summaries[name] = json.loads(completed.stdout)

    command("mixed", ["simulate", "examples/payload.bin", "-o", output/"mixed", "--faults", "examples/mixed-faults.json", "--seq-bits", 2, "--window", 2, "--chunk-size", 16, "--seed", 7, "--json"])
    command("verified", ["verify", output/"mixed", "--source", "examples/payload.bin", "--json"])
    command("replayed", ["replay", output/"mixed", "-o", output/"replayed", "--json"])
    command("timeouts", ["inspect", output/"mixed", "--event", "timeout", "--limit", 10])
    command("timeline", ["render", output/"mixed", "-o", output/"timeline.svg", "--limit", 12])
    common = ["--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1, "--timeout", 50, "--faults", "examples/wrap-alias.json", "--json"]
    command("alias_negative", ["simulate", "examples/alias.bin", "-o", output/"alias-negative", "--identity", "seq-only", *common], 3)
    command("alias_verified_failure", ["verify", output/"alias-negative", "--source", "examples/alias.bin", "--json"], 3)
    command("alias_replay", ["replay", output/"alias-negative", "-o", output/"alias-replayed", "--json"], 3)
    command("alias_protected", ["simulate", "examples/alias.bin", "-o", output/"alias-protected", *common])
    ack = ["--seq-bits", 2, "--window", 2, "--chunk-size", 1, "--delay-max", 1, "--timeout", 30, "--max-time", 500, "--faults", "examples/ack-alias.json", "--json"]
    command("ack_negative", ["simulate", "examples/alias.bin", "-o", output/"ack-negative", "--identity", "seq-only", *ack], 3)
    command("ack_protected", ["simulate", "examples/alias.bin", "-o", output/"ack-protected", *ack])
    command("ack_replay", ["replay", output/"ack-negative", "-o", output/"ack-replayed", "--json"], 3)
    (output/"summary.json").write_text(json.dumps(summaries,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"commands": count, "mixed_oracle": summaries["mixed"]["oracle"]["ok"],
                      "alias_first_mismatch": summaries["alias_negative"]["oracle"]["first_mismatch"],
                      "ack_oracle": summaries["ack_negative"]["oracle"]["ok"],
                      "replay_identical": summaries["replayed"]["replay_identical"]}, sort_keys=True))


if __name__ == "__main__":
    main()
