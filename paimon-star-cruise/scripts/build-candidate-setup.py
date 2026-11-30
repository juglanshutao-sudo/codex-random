"""Install the exact GIL toolchain in the project's work directory."""
from pathlib import Path
import os
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT / "work" / "deps" / "real-mcp"
COMMIT = "bcc75795ebf17271612332fc81645336686bd94c"
URL = "https://github.com/8itlab/genshin-miliastra-mcp.git"


def run(*args, cwd):
    subprocess.run(args, cwd=cwd, check=True)


if __name__ == "__main__":
    REPO.parent.mkdir(parents=True, exist_ok=True)
    if not REPO.exists():
        run("git", "clone", URL, str(REPO), cwd=ROOT)
        run("git", "checkout", "--detach", COMMIT, cwd=REPO)
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    if actual != COMMIT:
        raise SystemExit(f"Expected pinned checkout {COMMIT}, found {actual} in {REPO}")
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("Install Node.js 22.12 or later with npm")
    run(npm, "ci", "--no-audit", "--no-fund", cwd=REPO)
    run(npm, "run", "build:core", cwd=REPO)
