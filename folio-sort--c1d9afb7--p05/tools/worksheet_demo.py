"""Reproduce a pre-import group review with the bundled LOC and vendor records."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FILES = ["examples/sandburg.xml", "examples/vendor-staging.xml"]


def cli(cwd, *args):
    run = subprocess.run([sys.executable, "-B", str(ROOT / "folio.py"), *args],
                         cwd=cwd, check=True, capture_output=True, text=True)
    return json.loads(run.stdout)


def main():
    with tempfile.TemporaryDirectory() as folder:
        cwd = Path(folder)
        (cwd / "examples").mkdir()
        for name in FILES:
            shutil.copyfile(ROOT / name, cwd / name)
        sheet = cli(cwd, "--worksheet", *FILES)
        for case in sheet["cases"]:
            # Illustrative decisions made for this controlled exercise.
            case["decision"] = "confirmed" if case["kind"] == "control_conflict" else "dismissed"
            case["note"] = ("Contact vendor about A-104." if case["kind"] == "control_conflict"
                            else "Training example: keep both source records.")
        (cwd / "decisions.json").write_text(json.dumps(sheet), encoding="utf-8")
        archive = (ROOT / "examples/decisions.json").read_text(encoding="utf-8")
        assert sheet == json.loads(archive), "bundled worksheet differs from fresh CLI output"

        vendor = cwd / FILES[1]
        for scenario in ("reordered inputs", "edited second vendor title", "withdrawn vendor batch"):
            if scenario == "edited second vendor title":
                data = vendor.read_bytes().replace(b"slate roofs", b"stone roofs")
                vendor.write_bytes(data)
            paths = list(reversed(FILES)) if scenario != "withdrawn vendor batch" else FILES[:1]
            result = cli(cwd, "--decisions", "decisions.json", "--json", *paths)
            states = [(g["kind"], g["review"]["status"]) for g in result["groups"]]
            print(scenario, states, "retired", len(result["retired_cases"]))
            for g in result["groups"]:
                print(" ", g["kind"], g["fingerprint"], json.dumps(g["review"], ensure_ascii=False))
            if scenario == "reordered inputs":
                assert states == [("control_conflict", "confirmed"), ("edition_hint","dismissed")]
            elif scenario == "edited second vendor title":
                assert states == [("control_conflict", "changed"), ("edition_hint","dismissed")]
            else:
                assert states == [] and len(result["retired_cases"]) == 2


if __name__ == "__main__":
    main()
