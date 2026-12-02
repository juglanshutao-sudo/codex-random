"""Compare per-target choices with pip download using an offline wheelhouse.

python evidence/compare_pip.py PATH_TO_FIVE_WHEELS
No network calls. Output is a JSON record of both tools' filename choices.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "linux-x64": ["manylinux_2_17_x86_64", "manylinux2014_x86_64"],
    "windows-x64": ["win_amd64"],
    "mac-arm64": ["macosx_11_0_arm64"],
    "linux-arm64": ["manylinux_2_17_aarch64", "manylinux2014_aarch64"],
}
REQUIREMENTS = ["MarkupSafe>=3", "MarkupSafe==3.0.2", "packaging==24.*"]


def compare(wheelhouse):
    inventory = sorted(p for p in wheelhouse.iterdir() if p.is_file() and p.suffix == ".whl")
    expected = set((ROOT/"examples/wheels.txt").read_text().splitlines()[1:])
    if {p.name for p in inventory} != expected:
        raise SystemExit("Provide precisely the five wheels listed in examples/wheels.txt")
    results = []
    for target, platforms in CASES.items():
        for requirement in REQUIREMENTS:
            tool = subprocess.run(
                [sys.executable, ROOT/"wheel_tags.py", "check", "--wheelhouse", wheelhouse, "--target",
                 ROOT/"examples"/f"{target}.json", "--require", requirement, "--format", "json"],
                capture_output=True, text=True)
            if tool.returncode not in (0, 1):
                raise RuntimeError(tool.stderr)
            selected = json.loads(tool.stdout)["cells"][0]["selected"]
            ours = selected["filename"] if selected else None
            with tempfile.TemporaryDirectory() as dest:
                cmd = [sys.executable, "-m", "pip", "--disable-pip-version-check", "--no-cache-dir",
                       "download", "--no-index", "--find-links", str(wheelhouse), "--no-deps",
                       "--only-binary=:all:", "--implementation", "cp", "--python-version", "3.12",
                       "--abi", "cp312", "--dest", dest]
                for platform in platforms:
                    cmd.extend(("--platform", platform))
                pip = subprocess.run([*cmd, requirement], capture_output=True, text=True)
                names = [p.name for p in Path(dest).glob("*.whl")]
                if pip.returncode and "No matching distribution found" not in pip.stderr:
                    raise RuntimeError(pip.stderr)
                if len(names) != (1 if pip.returncode == 0 else 0):
                    raise RuntimeError(f"Unexpected pip artifacts: {names}")
            theirs = names[0] if names else None
            if ours != theirs:
                raise AssertionError((target, requirement, ours, theirs))
            results.append(dict(target=target, requirement=requirement, wheel_tags=ours, pip=theirs))
    import pip
    return {"pip_version": pip.__version__,
            "files_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in inventory},
            "matched": len(results), "cases": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheelhouse", type=Path)
    print(json.dumps(compare(parser.parse_args().wheelhouse.resolve()), indent=2))
