"""Offline packaging check and isolated CLI execution; preserve V1 evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", default="evidence/v3")
    options = parser.parse_args()
    generated = [ROOT / "build", ROOT / "borrow_lens.egg-info"]
    preexisting = {path for path in generated if path.exists()}
    evidence = ROOT / options.evidence_dir
    if evidence.resolve() == (ROOT / "evidence").resolve():
        raise SystemExit("V1 evidence is frozen; use evidence/v3 or a different output directory")
    evidence.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="install-check-", dir=ROOT) as temporary:
            target = Path(temporary) / "package"
            command = [sys.executable, "-m", "pip", "install", "--no-index", "--no-build-isolation",
                       "--no-deps", "--no-cache-dir", "--target", str(target), str(ROOT)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=40)
            (evidence / "install.txt").write_text(result.stdout + result.stderr)
            if result.returncode:
                raise RuntimeError(result.stderr)
            env = {**os.environ, "PYTHONPATH": str(target), "PYTHONDONTWRITEBYTECODE": "1"}
            location = subprocess.run([sys.executable, "-c", "import borrow_lens; print(borrow_lens.__file__)"],
                                      cwd=temporary, env=env, capture_output=True, text=True, check=True)
            if not location.stdout.startswith(str(target)):
                raise AssertionError("import came from source tree instead of installed package")
            for source in (ROOT / "borrow_lens").glob("*.py"):
                installed = target / "borrow_lens" / source.name
                if hashlib.sha256(source.read_bytes()).digest() != hashlib.sha256(installed.read_bytes()).digest():
                    raise AssertionError(f"installed source differs: {source.name}")
            execution = subprocess.run([str(target / "bin" / "borrow-lens"), "analyze",
                                        str(ROOT / "examples" / "last_use.own")], cwd=temporary, env=env,
                                       capture_output=True, text=True, timeout=10)
            (evidence / "installed-run.txt").write_text(execution.stdout + execution.stderr)
            if execution.returncode:
                raise RuntimeError(execution.stderr)
            explanation_run = subprocess.run([str(target / "bin" / "borrow-lens"), "analyze",
                str(ROOT / "examples" / "loop_conflict.own"), "--format", "json",
                "--dot", str(Path(temporary) / "installed.dot"), "--dot-focus", "D001"],
                cwd=temporary, env=env, capture_output=True, text=True, timeout=10)
            (evidence / "installed-explanation.json").write_text(explanation_run.stdout)
            if explanation_run.returncode != 1:
                raise RuntimeError(explanation_run.stderr)
            report = json.loads(explanation_run.stdout)
            why = report["static"]["diagnostics"][0]["why_live"]
            if why["node_path"] != [5, 6, 3] or why["execution_witness"] is not False:
                raise AssertionError("installed package lacks the expected static explanation")
            if "why-live D001" not in (Path(temporary) / "installed.dot").read_text():
                raise AssertionError("installed CLI did not export a focused explanation graph")
            (evidence / "install.json").write_text(json.dumps({
                "command": f"python3 scripts/check_install.py --evidence-dir {options.evidence_dir}",
                "offline_install_exit": result.returncode,
                "isolated_installed_cli_exit": execution.returncode, "installed_source_matches": True,
                "installed_explanation_exit": explanation_run.returncode, "installed_version": report["version"],
                "installed_why_live_path": why["node_path"], "installed_dot_focus_verified": True,
                "import_verified_from_target": True, "python": sys.version.split()[0]}, indent=2) + "\n")
            print("Offline install, source hashes, isolated CLI, why-live and focused DOT: PASS")
    finally:
        for path in generated:
            if path not in preexisting and path.exists():
                shutil.rmtree(path)


if __name__ == "__main__":
    main()
