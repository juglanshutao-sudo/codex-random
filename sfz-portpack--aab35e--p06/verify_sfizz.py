"""Exercise an actual sfizz instrument using a fixed upstream snapshot."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request


REVISION = "f5c6e29f23b8057867c08e88f5f6ac6738baa30b"
SUBDIR = "tests/TestFiles/SpecificBugs/MeatBassPizz"
BASE = f"https://raw.githubusercontent.com/sfztools/sfizz/{REVISION}/{SUBDIR}/"
ENTRY = "Programs/pizz.sfz"
BLOBS = {
    ENTRY: "2ddb151567bc49fbdbffa2aa27200d3ab7517a27",
    "Samples/pizz/a0_vl4_rr1.wav": "680959f016a007ece090e48501e5db29b2bef962",
    "Samples/pizz/a0_vl4_rr2.wav": "8a5361632c16174197f5caa5fba12d73b51d524d",
    "Samples/pizz/a0_vl4_rr3.wav": "88b7d8185ade1af87e6e50f342e18b7a5acb57e4",
    "Samples/pizz/a0_vl4_rr4.wav": "32a2439f8f2d466007aa19586d2fdd5da995286f",
}


def run(*args, success=True):
    env = dict(os.environ, PYTHONUTF8="1")
    command = [sys.executable, str(Path(__file__).with_name("sfzpack.py").resolve()), *map(str, args)]
    process = subprocess.run(command, capture_output=True, encoding="utf-8", env=env)
    if (process.returncode == 0) != success:
        raise RuntimeError(f"{args[0]} returned {process.returncode}: {process.stderr or process.stdout}")
    return process.stdout if success else process.stderr


def require(condition, explanation):
    if not condition:
        raise AssertionError(explanation)


def git_identity(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def send(sender, package, local):

    for name, blob_sha in BLOBS.items():
        if local:
            data = (local / name).read_bytes()
        else:
            with urllib.request.urlopen(BASE + name, timeout=45) as response:
                data = response.read()
        require(git_identity(data) == blob_sha, "wrong upstream blob for " + name)
        path = sender / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(run("pack", sender, ENTRY, package).strip())
    print("Archive SHA-256", hashlib.sha256(package.read_bytes()).hexdigest())


def receive(work, package):
    accent_probe = work / "Caf\u00e9"
    accent_probe.touch()
    aliases = (work / "Cafe\u0301").exists()
    case_aliases = (work / "caf\u00e9").exists()
    accent_probe.unlink()
    print(f"Platform={platform.system()} temp-volume NFC/NFD aliases={aliases} case aliases={case_aliases}")
    recipient = work / "Moved to receiver"
    recipient.mkdir()
    moved = recipient / "Delivery.zip"
    shutil.copyfile(package, moved)
    print("Received archive SHA-256", hashlib.sha256(moved.read_bytes()).hexdigest())
    destination = recipient / "Restored library"
    print(run("unpack", moved, destination).strip())
    received = json.loads(run("scan", destination, ENTRY))
    require({r["path"] for r in received["files"]} == set(BLOBS), "received file names differ")
    for row in received["files"]:
        data = (destination / row["path"]).read_bytes()
        require(git_identity(data) == BLOBS[row["path"]], "received upstream blob differs: " + row["path"])
        require(hashlib.sha256(data).hexdigest() == row["sha256"], "received manifest SHA-256 differs")
    require(len(received["references"]) == 4, "expected four round-robin sample instructions")
    for ref in received["references"]:
        text = (destination / ref["source"]).read_text(encoding="utf8").splitlines()[ref["line"] - 1]
        require(Path(ref["target"]).name in text, "line does not name original sample")
    sample = "Samples/pizz/a0_vl4_rr3.wav"
    (destination / sample).unlink()
    failure = run("scan", destination, ENTRY, success=False)
    require(f"{ENTRY}:18:" in failure and "rr3.wav" in failure, failure)
    hits = json.loads(run("locate", moved, "a0_vl4_rr3.wav"))
    require(len(hits) == 1 and hits[0]["references"] == [ENTRY + ":18"], hits)
    print(f"Located {sample} at {hits[0]['references'][0]}")
    print(run("restore", moved, destination, sample).strip())
    require(json.loads(run("scan", destination, ENTRY)) == received, "post-repair inventory differs")
    print(f"Verified original mapping and all four WAVs from sfizz {REVISION}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="local copy of upstream MeatBassPizz directory")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--send", type=Path, help="create a new ZIP to pass to another operating system")
    modes.add_argument("--receive", type=Path, help="verify and repair an existing sender ZIP offline")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="sfz-meatbass-") as directory:
        work = Path(directory)
        if args.receive:
            receive(work, args.receive)
        else:
            package = args.send or work / "pizz.zip"
            sender = work / "Original"
            send(sender, package, args.source)
            shutil.rmtree(sender)
            if not args.send:
                receive(work, package)
