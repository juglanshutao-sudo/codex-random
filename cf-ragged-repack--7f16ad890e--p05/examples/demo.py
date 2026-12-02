"""Exercise the public CLI in both directions on an indexed or contiguous file."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    proc = subprocess.run([sys.executable, str(ROOT / "ragged.py"), *map(str, args)],
                          text=True, capture_output=True, check=False)
    if proc.returncode:
        raise SystemExit(proc.stderr.strip())
    return json.loads(proc.stdout)


def demo(source, output):
    if not output.is_dir():
        output.mkdir(parents=True)
    state = run("audit", source)
    target = "contiguous" if state["layout"] == "indexed" else "indexed"
    print(json.dumps({"input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(), "audit": state}))
    grouped, restored = output / f"{target}.nc", output / "restored.nc"
    for new, destination, form in [(source, grouped, target), (grouped, restored, state["layout"])]:
        print(json.dumps({"output": destination.name, "report": run("repack", new, destination, "--to", form)}))
    print(json.dumps({"verify": run("verify", source, restored)}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, default=ROOT / "examples" / "weather-stream.nc")
    p.add_argument("--output", type=Path, help="directory for saved artifacts; uses temporary output if omitted")
    a = p.parse_args()
    if a.output:
        demo(a.source, a.output)
    else:
        with tempfile.TemporaryDirectory() as directory:
            demo(a.source, Path(directory))
