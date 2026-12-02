"""Run the delivered CLI, reopen its outputs, preserve compact genuine evidence."""
from pathlib import Path
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "artifacts/demo"
    target = target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    runs = []
    def run(args, expected=0):
        command = [sys.executable, "-m", "history_witness", *map(str, args)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=40)
        if result.returncode != expected:
            raise RuntimeError((command, result.returncode, result.stdout, result.stderr))
        output = json.loads(result.stdout or result.stderr)
        runs.append({"command": ["python3", "-m", "history_witness", *[str(a).replace(str(ROOT) + "/", "") for a in args]],
                     "exit_code": result.returncode, "summary": {k: v for k, v in output.items() if k not in ("witness", "trials", "partition", "diagnostics")}})
        return output
    for kind in ("cas", "queue", "set"):
        for implementation in ("locked", "racy"):
            name = f"{kind}-{implementation}"
            h, report = target / f"{name}.jsonl", target / f"{name}.analysis.json"
            run(["record", "--kind", kind, "--implementation", implementation, "--output", h])
            args = ["check", h, "--output", report, "--svg", target / f"{name}.svg"]
            if implementation == "locked":
                args += ["--witness", target / f"{name}.witness.json"]
            run(args, 0 if implementation == "locked" else 1)
            if implementation == "locked":
                run(["replay", target / f"{name}.witness.json", "--output", target / f"{name}.replay.json"])
            else:
                run(["minimize", h, "--output", target / f"{name}.minimal.jsonl", "--report", target / f"{name}.reduction.json"])
    for name in ("pending-observed", "atomic-torn-read", "overlap-register", "independent-keys"):
        expected = 1 if name == "atomic-torn-read" else 0
        run(["check", f"examples/{name}.jsonl", "--output", target / f"{name}.analysis.json",
             "--witness", target / f"{name}.witness.json", "--svg", target / f"{name}.svg"], expected)
        if not expected:
            run(["replay", target / f"{name}.witness.json"])
    for flag, value in (("--max-states", "0"), ("--max-steps", "0"), ("--max-seconds", "0")):
        run(["check", "examples/double-cas.jsonl", flag, value], 2)
    (target / "run-log.json").write_text(json.dumps(runs, ensure_ascii=False, indent=2) + "\n")
    print(f"{len(runs)} actual CLI commands, all expected exit codes; evidence in {target}")


if __name__ == "__main__":
    main()
