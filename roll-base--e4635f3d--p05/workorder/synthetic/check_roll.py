"""Rehearse the synthetic five-frame picking workflow using fresh CLI processes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
import tifffile

from make_roll import generate


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def folder_hashes(path):
    return {p.name: digest(p) for p in sorted(path.iterdir()) if p.is_file()}


def decisions(folder):
    return {f["frame"]: f["status"] for f in json.loads((folder / "report.json").read_text())["frames"]}


def positive(frame):
    return f"positive-{frame}.tif"


def rehearse(cli, work):
    work.mkdir(parents=True, exist_ok=False)
    inputs = generate(work / "roll")
    source = work / "roll" / "scans"
    original = folder_hashes(source)
    commands = []

    def run(*args, reject=False):
        args = [str(a) for a in args]
        result = subprocess.run([sys.executable, "-B", str(cli), *args], cwd=work,
                                capture_output=True, text=True)
        commands.append({"argv": args, "code": result.returncode,
                         "stdout": result.stdout.strip(), "stderr": result.stderr.strip()})
        if (reject and result.returncode != 2) or (not reject and result.returncode != 0):
            raise RuntimeError(f"{args!r} gave {result.returncode}: {result.stderr}")
        return result

    r = "source.json"
    run("init", "roll/scans", r, "--linear")
    run("set", r, "01", "--base-a", *inputs["base_a"], "--neutral", *inputs["neutral"])
    for f in inputs["frames"]:
        run("set", r, f["id"], "--crop", *inputs["crop"], "--check", *inputs["base_a"])
    run("set", r, "05", "--base-b", *inputs["base_a"])
    failed = run("lock", r, reject=True)
    assert "G" in failed.stderr and "05" in failed.stderr, failed.stderr
    run("set", r, "01", "--base-b", *inputs["base_b"])
    run("lock", r)
    run("export", r, "initial")
    initial = work / "initial"
    assert list(decisions(initial).values()) == ["OK", "CHECK", "RESCAN", "OK", "CHECK"]
    with (initial / "locations.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    locations = {(r["frame"], r["flag"], r["channel"]):
                 (int(r["pixels"]), int(r["first_source_x"]), int(r["first_source_y"])) for r in rows}
    assert locations["03", "sensor_light", "G"] == (54, 73, 47)
    for channel in "RGB":
        assert locations["02", "output_white", channel] == (150, 57, 29)
    flags = tifffile.imread(initial / "flags-03.tif")
    report = json.loads((initial / "report.json").read_text())
    hit = (flags[..., 1] & report["flag_bits"]["sensor_light"]) != 0
    expected = np.zeros((68, 108), dtype=bool)
    expected[35:41, 63:72] = True
    np.testing.assert_array_equal(hit, expected)

    run("trial", "initial/recipe.json", "02", "span", "--span", 1.8)
    # Branch beside the portable recipe so its relative source paths remain valid.
    edit = "span/pick.json"
    shutil.copyfile(work / "span" / "recipe.json", work / edit)
    run("set", edit, "05", "--check", *inputs["base_b"])
    run("set", edit, "03", "--bypass", "on")
    run("lock", edit)
    run("export", edit, "picked")
    picked = work / "picked"
    assert list(decisions(picked).values()) == ["OK", "OK", "BYPASS", "OK", "OK"]
    assert not (picked / positive("03")).exists()
    for f in ("01", "04", "05"):
        assert digest(initial / positive(f)) == digest(picked / positive(f))
    assert digest(initial / positive("02")) != digest(picked / positive("02"))
    run("list", "picked/recipe.json")
    run("export", "picked/recipe.json", "reopened")
    reopened = folder_hashes(work / "reopened")
    assert folder_hashes(picked) == reopened
    # Restore all three frame-local decisions and compare to the first published roll.
    revert = "reopened/revert.json"
    shutil.copyfile(work / "reopened" / "recipe.json", work / revert)
    run("set", revert, "02", "--shared-span")
    run("set", revert, "03", "--bypass", "off")
    run("set", revert, "05", "--check", *inputs["base_a"])
    run("lock", revert)
    run("export", revert, "restored")
    assert folder_hashes(initial) == folder_hashes(work / "restored")
    assert original == folder_hashes(source)
    summary = {
        "source_kind": inputs["source_kind"], "frames": len(original),
        "initial": decisions(initial), "picked": decisions(picked),
        "crop_xy": [10,12], "sensor_light_G": {"frame":"03", "pixels":54, "first_source_xy":[73,47],
                                               "first_mask_xy":[63,35]},
        "first_highlight_original_xy": [57,29], "highlight_pixels_per_channel":150,
        "changed_positive": "02", "withheld_positive":"03", "unchanged_positives":["01","04","05"],
        "reopened_identical_files":len(reopened), "restored_identical_files":len(folder_hashes(initial)),
        "unchanged_source_sha256":original, "commands":commands,
    }
    (work / "workflow.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"Verified five source TIFFs, {len(commands)} CLI processes, {len(reopened)} reopened files and "
          f"{len(folder_hashes(initial))} restored files. Evidence: {work / 'workflow.json'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_directory", type=Path)
    p.add_argument("--cli", type=Path, default=Path("rollbase.py"),
                   help="Path to rollbase.py (default: from current working directory)")
    args = p.parse_args()
    rehearse(args.cli.resolve(), args.new_directory.resolve())
