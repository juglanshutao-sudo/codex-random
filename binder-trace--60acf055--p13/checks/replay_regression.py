"""Independent CLI regressions for review findings P13-S1 and P13-S2."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-B", str(ROOT / "binder.py")]


def run(*args, status=0):
    result = subprocess.run([*CLI, *args], text=True, capture_output=True)
    assert result.returncode == status, (args, result.stderr)
    return result.stdout if status == 0 else result.stderr


with TemporaryDirectory() as tmp:
    saved = Path(tmp) / "example.json"
    raw = run("trace", "(λa.a) ((λb.b) y)", "--json", "--steps", "2")
    for target, addition in [('"status":', '"status":"step_limit", '),
                             ('"action":', '"action":"step_limit", '),
                             ('"action":', '"action":"reduce", ')]:
        saved.write_text(raw.replace(target, addition + target, 1), encoding="utf-8")
        assert "duplicate trace field" in run("replay", str(saved), status=2)
    saved.write_text(raw, encoding="utf-8")
    for i, action in enumerate(("reduce", "reduce", "normal_form")):
        text = run("replay", str(saved), "--step", str(i))
        assert f"frame {i}  |  {action}  |  {i} β steps taken" in text
        assert "complete trace  |  normal_form  |  2 β steps" in text
    for s, n, status in [("(λx.x) y", 0, "step_limit"), ("y", 0, "normal_form")]:
        saved.write_text(run("trace", s, "--json", "--steps", str(n)), encoding="utf-8")
        assert f"frame 0  |  {status}" in run("replay", str(saved), "--step", "0")
print("P13-S1 passed: conflicting top-level, nested and identical duplicate fields rejected")
print("P13-S2 passed: initial, intermediate, final and zero-budget current frame distinguished from full trace")
