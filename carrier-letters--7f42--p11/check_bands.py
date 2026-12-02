"""Run the P11 band-range regression, including two complete alternate productions."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from src.sound import bank, carrier, rms, speech, vocode

ROOT = Path(__file__).resolve().parent


def sweep(temp):
    dry = speech("A red mitten rode up alone.", "slt", temp)
    material = carrier("lift", len(dry), 117)
    result = []
    for count in range(4, 73):
        weights = bank(count)
        mass = weights.sum(axis=1)
        with np.errstate(all="raise"):
            wet = vocode(dry, material, count)
        assert np.all(weights >= 0) and np.min(mass) > 0, count
        assert np.max(abs(weights.sum(axis=0) - 1)) < 1e-10, count
        assert len(wet) == len(dry) and np.all(np.isfinite(wet)) and rms(wet) > .01, count
        result.append({"bands": count, "min_row_mass": float(min(mass)), "wet_rms": float(rms(wet))})
    for bad in (3, 73, 4.5):
        try:
            bank(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted invalid band count {bad}")
    return result


def production(root, count):
    # A private source copy exercises the real release entry point without touching the score.
    src = root / str(count)
    src.mkdir()
    shutil.copy2(ROOT/"render.py", src)
    shutil.copytree(ROOT/"src", src/"src", ignore=shutil.ignore_patterns("__pycache__"))
    (src/"score").mkdir()
    score = json.loads((ROOT/"score/letters.json").read_text())
    for scene in score["scenes"]:
        scene["bands"] = count
    (src/"score/letters.json").write_text(json.dumps(score,ensure_ascii=False))
    env = {**os.environ, "OPENBLAS_NUM_THREADS":"1"}
    rendered = subprocess.run([sys.executable, "render.py"],cwd=src,env=env,
                              capture_output=True,text=True,check=True)
    check = subprocess.check_output([sys.executable,str(ROOT/"verify.py"),"--release",str(src/"release")],
                                    env=env,text=True)
    metrics = json.loads(check)
    if count == 32:
        approved = json.loads((ROOT/"evidence/rebuild-v3.json").read_text())["matching_artifacts"]
        assert metrics["files_sha256"] == approved
        for name in approved:
            assert (src/"release"/name).read_bytes() == (ROOT/"release"/name).read_bytes()
    return dict(bands=count, render=rendered.stdout.strip(), frames=metrics["frames"],
                peak=metrics["peak"], release_hashes=metrics["files_sha256"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renders",action="store_true",help="also rebuild full media at 32, 64 and 72")
    parser.add_argument("--save",type=Path)
    args = parser.parse_args()
    temp = ROOT/".work"
    temp.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=temp) as folder:
        root = Path(folder)
        report = {"range":sweep(root)}
        if args.renders:
            report["productions"] = [production(root, n) for n in (32,64,72)]
    print(f"{len(report['range'])} integer settings produced finite speech; all filter rows have support")
    for item in report.get("productions",[]):
        print(item["bands"],item["render"],item["release_hashes"]["master.flac"])
    if args.save:
        args.save.write_text(json.dumps(report,indent=2)+"\n")


if __name__ == "__main__":
    main()
