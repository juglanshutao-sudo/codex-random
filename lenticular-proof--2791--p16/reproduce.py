"""Rebuild original plates, plan, print files and previews, then perturb the saved phase."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, __version__ as pillow_version

from example import details, gallery, prepare
from proof import digest

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "demo"


def cli(work, *args, expected=0):
    result = subprocess.run([sys.executable, str(ROOT / "proof.py"), *map(str, args)], cwd=work,
                            text=True, capture_output=True)
    if result.returncode != expected:
        raise RuntimeError((result.returncode, result.stdout, result.stderr))
    print(result.stdout.strip())


def main():
    print(f"Python {sys.version.split()[0]}; Pillow {pillow_version}")
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        prepare(base)
        cli(base, "init", "shoal.json", *sorted((base / "frames").glob("*.png")), "--phase", "0.125")
        cli(base, "build", "shoal.json", "proof")
        gallery(base, base / "proof")
        details(base, base / "proof")
        artifacts = sorted(f.relative_to(DEMO) for f in DEMO.rglob('*') if f.is_file())
        for rel in artifacts:
            path = base / rel
            if digest(path) != digest(DEMO / rel):
                raise RuntimeError(f"reference byte mismatch: {rel}")
            if path.suffix in (".png", ".gif"):
                with Image.open(path) as im:
                    for i in range(im.n_frames):
                        im.seek(i)
                        im.load()
                    print(f"OPEN {rel}: {im.format}, {im.size}, {im.n_frames} frame(s)")
        print(f"{len(artifacts)} matching published files (SHA-256)")
        cli(base, "check", "shoal.json", "proof/interlaced.png", "reopen")
        fresh = base / "reopen/preflight.json"
        if digest(fresh) != digest(base / "proof/preflight.json"):
            raise RuntimeError("standalone check report differs")
        altered = json.loads((base / "shoal.json").read_text())
        altered["phase"] = "0.375"
        (base / "shift.json").write_text(json.dumps(altered))
        cli(base, "check", "shift.json", "proof/interlaced.png", "wrong-phase", expected=1)
        failed = json.loads((base / "wrong-phase/preflight.json").read_text())
        print("quarter-cycle offset wrong pixels by view:", [v["wrong_pixels"] for v in failed["views"]])
        print("physical print: not measured")


if __name__ == "__main__":
    main()
