"""Offline packaging check, isolated import and installed CLI execution."""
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
    generated = [ROOT / "build", ROOT / "borrow_lens.egg-info"]
    preexisting = {path for path in generated if path.exists()}
    evidence = ROOT / "evidence"
    evidence.mkdir(exist_ok=True)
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
            (evidence / "install.json").write_text(json.dumps({
                "command": "python3 scripts/check_install.py", "offline_install_exit": result.returncode,
                "isolated_installed_cli_exit": execution.returncode, "installed_source_matches": True,
                "import_verified_from_target": True, "python": sys.version.split()[0]}, indent=2) + "\n")
            print("Offline install, installed source hashes and isolated installed CLI: PASS")
    finally:
        for path in generated:
            if path not in preexisting and path.exists():
                shutil.rmtree(path)


if __name__ == "__main__":
    main()
