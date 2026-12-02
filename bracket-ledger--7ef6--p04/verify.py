"""Verify solver boundaries, demonstration and all frozen research artifacts."""
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from experiment import study


def main():
    root = Path(__file__).resolve().parent
    def command(*args, check=True):
        return subprocess.run([sys.executable, *args], cwd=root, check=check, capture_output=True, text=True)
    suite = command("-m", "unittest", "-v")
    print(suite.stderr.rstrip())
    evidence = root/"evidence"
    from stress import run as sensitivity
    grid, _ = sensitivity()
    assert grid == (evidence/"sensitivity.csv").read_text()
    assert json.loads(command("probe.py").stdout) == json.loads((evidence/"v0.json").read_text())
    assert json.loads(command("cli.py","solve","quadratic_-3_1").stdout) == json.loads((evidence/"demo.json").read_text())
    assert "flat_seventh" in command("cli.py","list").stdout
    assert command("cli.py","solve","unknown",check=False).returncode == 2
    assert command("cli.py","solve","flat_seventh","--budget","2",check=False).returncode == 1
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)
        summary = study(out)
        for name in ("runs.csv","summary.json"):
            assert (evidence/name).read_bytes() == (out/name).read_bytes(), name
        name = "traces.jsonl.gz"
        assert gzip.decompress((out/name).read_bytes()) == gzip.decompress((evidence/name).read_bytes())
    print(f"{summary['audited_runs']} runs, {summary['evaluated_samples']} calls, "
          f"{summary['invalid_enclosures']} invalid enclosures; raw study and CLI demo reproduced.")


if __name__ == "__main__":
    main()
