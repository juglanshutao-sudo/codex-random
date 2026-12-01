"""Run a handoff, reopen its receipt and simulate recovery. Output a JSON audit."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

project = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as work:
    def call(script, *args):
        return subprocess.run([sys.executable, "-B", str(project / script), *args],
                              cwd=work, capture_output=True, text=True)

    call("examples/make_demo.py", ".").check_returncode()
    result = call("bag_delta.py", "before", "after", "-o", "report.json")
    assert result.returncode == 1
    receipt = json.loads(Path(work, "report.json").read_text())
    sample = Path(work, "after", "data", "bin 1")
    original = sample.read_bytes()
    sample.write_bytes(b"bad transfer\n")
    bad = call("bag_delta.py", "before", "after", "-o", "bad.json")
    diagnostic = json.loads(Path(work, "bad.json").read_text())
    assert bad.returncode == 2 and diagnostic["comparison"] is None
    sample.write_bytes(original)
    recovery = call("bag_delta.py", "before", "after", "--json")
    assert recovery.returncode == 1 and json.loads(recovery.stdout) == receipt
    print(json.dumps(dict(exit_codes=[result.returncode, bad.returncode, recovery.returncode],
                          terminal=result.stdout.splitlines(), reopened_report=receipt,
                          corruption=diagnostic["after"]["errors"],
                          recovered_report_identical=True), indent=2))
