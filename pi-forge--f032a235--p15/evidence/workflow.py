"""Exercise actual CLI calls. A certificate survives a save/reopen round trip."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def run(*args, expected=0):
    result = subprocess.run([sys.executable, "-B", "-m", "piforge", *args],
                            capture_output=True, text=True)
    if result.returncode != expected:
        raise RuntimeError(f"{args}: rc={result.returncode}: {result.stderr}")
    return json.loads(result.stdout)


def main():
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "cert.json"
        for case in ("drag", "pendulum", "pipe", "dimensionless"):
            spec = f"examples/{case}.json"
            cert = run("derive", spec)
            path.write_text(json.dumps(cert), encoding="utf-8")
            checked = run("verify", spec, str(path))
            print(case, checked, cert["formulas"])
        for case, product, status in (("drag","reynolds",0), ("pipe","pipe-friction",0),
                                      ("drag","pressure-mistake",1)):
            result = run("check", f"examples/{case}.json", f"examples/{product}.json", expected=status)
            print(product, "exit", status, result)


if __name__ == "__main__":
    main()
