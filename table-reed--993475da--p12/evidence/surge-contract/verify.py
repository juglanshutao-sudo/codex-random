#!/usr/bin/env python3
"""Compare two Table Reed public CLIs in disposable, identically named directories."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile

import numpy
import scipy


COMMIT = "2cb25abb990d5c673b575d37a2c48078cc350a00"
PROJECT = "table-reed--993475da--p12"
TREE = "c580100d40eb73e36155c990bb6ae06a74eb01e2"
# All 28 files in the baseline's "examples/" and "table_reed.py".
BASELINE_INPUTS = "71859c166a2aba0191ebb87ae90415bb10efe344008dd4d9667933c76f5993f9"
OLD_BANK = "examples/estuary-bank"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def files(root):
    return {p.relative_to(root).as_posix(): sha(p.read_bytes())
            for p in sorted(root.rglob("*")) if p.is_file()}


def tree_hash(file_hashes):
    return sha(json.dumps(file_hashes, sort_keys=True, separators=(",", ":")).encode())


def equal(left, right, context):
    if left != right:
        raise ValueError(f"{context} differs:\nbaseline/expected {left}\ncandidate/actual {right}")


def unpack_baseline(repo, root):
    git = ["git", "-C", str(repo)]
    actual = subprocess.check_output(git + ["rev-parse", f"{COMMIT}:{PROJECT}"], text=True).strip()
    equal(TREE, actual, "Git project tree")
    top = subprocess.check_output(git + ["rev-parse", "--show-toplevel"], text=True).strip()
    raw = subprocess.check_output(["git", "archive", TREE, "--", "examples", "table_reed.py"], cwd=top)
    with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
        for member in archive:
            if member.isfile():
                dest = root / member.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.extractfile(member).read())


def cli(source, cwd, args, status=0):
    result = subprocess.run([sys.executable, str(source / "table_reed.py"), *args],
                            cwd=cwd, capture_output=True)
    require(result.returncode == status, f"{args}: rc={result.returncode}, stderr={result.stderr!r}")
    return {"argv": args, "exit": result.returncode, "stdout": result.stdout.decode("utf-8"),
            "stderr": result.stderr.decode("utf-8")}


def chunks(path):
    data = path.read_bytes()
    equal((b"RIFF", len(data) - 8, b"WAVE"), struct.unpack_from("<4sI4s", data), path)
    pos, result = 12, {}
    while pos < len(data):
        tag, length = struct.unpack_from("<4sI", data, pos)
        pos += 8
        require(tag not in result and pos + length <= len(data), f"invalid chunk at {pos} in {path}")
        result[tag] = data[pos:pos + length]
        pos += length + length % 2
    equal(len(data), pos, path)
    return result


def bank_report(path):
    manifest = json.loads((path / "manifest.json").read_bytes())
    count, size = manifest["count"], manifest["size"]
    snapshots = files(path)
    frame_paths = [f"frames/{f:03}.wav" for f in range(count)]
    equal(sorted([*frame_paths, "manifest.json", "recipe.json", "packed.wav", "spectrum.csv"]),
          sorted(snapshots), "bank members")
    packed = chunks(path / "packed.wav")
    equal([b"fmt ", b"cue ", b"data"], list(packed), "packed chunk sequence")
    pcm24 = struct.pack("<HHIIHH", 1, 1, 48000, 144000, 3, 24)
    equal(pcm24, packed[b"fmt "], "packed PCM24 format")
    marks = [(i + 1, i * size, b"data", 0, 0, i * size) for i in range(count)]
    equal((count,), struct.unpack_from("<I", packed[b"cue "]), "cue count")
    equal(marks, list(struct.iter_unpack("<II4sIII", packed[b"cue "][4:])), "complete cue records")
    equal(count * size * 3, len(packed[b"data"]), "packed PCM24 length")
    for i, filename in enumerate(frame_paths):
        single = chunks(path / filename)
        equal([b"fmt ", b"data"], list(single), filename)
        equal(pcm24, single[b"fmt "], filename)
        equal(packed[b"data"][i * size * 3:(i + 1) * size * 3], single[b"data"], filename)
    return {"members": len(snapshots), "tree_sha256": tree_hash(snapshots), "frames": count,
            "samples_per_frame": size, "fit_in_manifest": "fit" in manifest,
            "metadata_sha256": {k: snapshots[k] for k in ("manifest.json", "recipe.json", "spectrum.csv")},
            "packed_wav_sha256": snapshots["packed.wav"], "packed_pcm24_sha256": sha(packed[b"data"]),
            "cue_body_sha256": sha(packed[b"cue "]),
            "individual_wavs_tree_sha256": tree_hash({k: snapshots[k] for k in frame_paths})}


def legacy(source, cwd, example_paths):
    cwd.mkdir()
    for name in example_paths:
        out = cwd / "examples" / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / "examples" / name, out)
    commands = [
        (["audit", OLD_BANK], 0),
        (["build", "examples/estuary.json", "fixed", "--frames", "17"], 0),
        (["build", "examples/estuary.json", "auto"], 0),
        (["audit", "fixed"], 0),
        (["audit", "auto"], 0),
        (["scan", OLD_BANK, "preview.wav", "--hz", "196", "--seconds", "4"], 0),
        (["import-wave", "fixed/packed.wav", "recovered.json"], 0),
        (["build", "recovered.json", "reopened"], 0),
        (["audit", "reopened"], 0),
        (["import-wave", "examples/organ-157.wav", "organ.json", "--size", "157",
          "--target-size", "2048", "--floor-db", "-180"], 0),
        (["build", "examples/estuary.json", "fixed", "--frames", "17"], 1),
        (["scan", OLD_BANK, "preview.wav", "--hz", "196", "--seconds", "4"], 1),
        (["import-wave", "fixed/frames/000.wav", "unmarked.json"], 1),
    ]
    logs = [cli(source, cwd, args, status) for args, status in commands]
    require(not (cwd / "unmarked.json").exists(), "unmarked import published a file")
    banks = {name: bank_report(cwd / name) for name in (OLD_BANK, "fixed", "auto", "reopened")}
    return {"commands": logs, "banks": banks,
            "output_sha256": {n: sha((cwd / n).read_bytes()) for n in ("preview.wav", "recovered.json", "organ.json")}}


def opt_in(source, cwd):
    original = files(cwd)
    export = cli(source, cwd, ["export-surge", OLD_BANK, "host.wav"])
    host = (cwd / "host.wav").read_bytes()
    equal(host, (source / "examples/Estuary-Surge-XT.wav").read_bytes(), "distributed Surge WAV")
    equal(dict(original, **{"host.wav": sha(host)}), files(cwd), "successful export filesystem")
    logs = [export]
    for name in ("host.wav", f"{OLD_BANK}/packed.wav"):
        logs.append(cli(source, cwd, ["export-surge", OLD_BANK, name], 1))
    equal(dict(original, **{"host.wav": sha(host)}), files(cwd), "existing output rejection filesystem")
    shutil.copytree(cwd / OLD_BANK, cwd / "damaged")
    shutil.copyfile(cwd / "damaged/frames/002.wav", cwd / "damaged/frames/001.wav")
    before = files(cwd)
    logs.append(cli(source, cwd, ["export-surge", "damaged", "invalid.wav"], 1))
    equal(before, files(cwd), "damaged bank rejection filesystem")
    return {"commands": logs, "source_bank_after_sha256": tree_hash(files(cwd / OLD_BANK)),
            "host_wav_sha256": sha(host)}


def main():
    project = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=project, help="project containing candidate table_reed.py")
    parser.add_argument("--baseline", type=Path, help="project extracted from the pinned commit")
    parser.add_argument("--git-repo", type=Path, default=project, help="repository containing the pinned tree")
    args = parser.parse_args()
    candidate = args.candidate.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        if args.baseline:
            base = args.baseline.resolve()
        else:
            base = scratch / "source"
            unpack_baseline(args.git_repo.resolve(), base)
        original_examples = files(base / "examples")
        inputs = {"examples/" + k: v for k, v in original_examples.items()}
        inputs["table_reed.py"] = sha((base / "table_reed.py").read_bytes())
        equal(BASELINE_INPUTS, tree_hash(inputs), "pinned baseline program and examples")
        for name, expected in original_examples.items():
            equal(expected, sha((candidate / "examples" / name).read_bytes()), f"saved example {name}")
        equal(files(base / OLD_BANK), files(candidate / OLD_BANK), "saved bank tree")
        old, new = scratch / "old", scratch / "new"
        baseline_run = legacy(base, old, original_examples)
        candidate_run = legacy(candidate, new, original_examples)
        equal(baseline_run, candidate_run, "CLI results")
        equal(files(old), files(new), "complete legacy working directories")
        result = {
            "baseline_commit": COMMIT, "baseline_project_tree": TREE,
            "baseline_program_and_examples_sha256": BASELINE_INPUTS,
            "baseline_cli_sha256": inputs["table_reed.py"],
            "candidate_cli_sha256": sha((candidate / "table_reed.py").read_bytes()),
            "versions": {"python": platform.python_version(), "numpy": numpy.__version__, "scipy": scipy.__version__},
            "original_example_files": len(original_examples), "original_examples_tree_sha256": tree_hash(original_examples),
            "identical_legacy_workdir_files": len(files(old)), "legacy_workdir_tree_sha256": tree_hash(files(old)),
            "identical_legacy_results": baseline_run, "opt_in": opt_in(candidate, new)}
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
