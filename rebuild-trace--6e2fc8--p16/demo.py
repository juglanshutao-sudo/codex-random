"""Replay an editor's revision in a temporary copy and audit the resulting kit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent


def cli(root, mode, *targets):
    proc = subprocess.run([sys.executable, "-B", str(HERE / "rebuild.py"), mode,
                           "-f", str(root / "build.json"), "--json", *targets],
                          capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def statuses(report):
    return {event["target"]: event["status"] for event in report["targets"]}


def audit(root):
    """Read exported bytes as a recipient, independent of build-system internals."""
    data = root / "source"
    expected_reader = (data / "check-in.txt").read_bytes() + b"\n" + (data / "closing.txt").read_bytes()
    expected_station = json.loads((data / "station.json").read_bytes())
    archive_path = root / "dist" / "reader-kit.zip"
    with zipfile.ZipFile(archive_path) as archive:
        assert sorted(archive.namelist()) == ["SHA256SUMS", "reader.txt", "station.json"]
        assert archive.testzip() is None
        assert archive.read("reader.txt") == expected_reader
        assert json.loads(archive.read("station.json")) == expected_station
        lines = archive.read("SHA256SUMS").decode().splitlines()
        checked = {}
        for line in lines:
            checksum, filename = line.split("  ")
            assert hashlib.sha256(archive.read(filename)).hexdigest() == checksum
            checked[filename] = checksum
        assert sorted(checked) == ["reader.txt", "station.json"]
    return hashlib.sha256(archive_path.read_bytes()).hexdigest()


def replay(place):
    work = place / "editor"
    shutil.copytree(HERE / "example", work)
    first = cli(work, "build")
    before_hash = audit(work)
    repeat = cli(work, "build")
    station = work / "source" / "station.json"
    station.write_text(json.dumps(json.loads(station.read_text()), indent=4) + "\n")
    whitespace = cli(work, "build")
    assert statuses(whitespace) == {"reader.txt": "reuse", "station.json": "rebuild",
                                     "SHA256SUMS": "reuse", "reader-kit.zip": "reuse"}
    assert audit(work) == before_hash

    opening = work / "source" / "check-in.txt"
    when = opening.stat()
    old = opening.read_text()
    updated = old.replace("left-hand socket", "right-hand socket")
    assert old != updated
    opening.write_text(updated)
    os.utime(opening, ns=(when.st_atime_ns, when.st_mtime_ns))
    prediction = cli(work, "explain")
    incremental = cli(work, "build")
    assert prediction["targets"] == incremental["targets"]
    assert statuses(incremental) == {"reader.txt": "rebuild", "station.json": "reuse",
                                      "SHA256SUMS": "rebuild", "reader-kit.zip": "rebuild"}
    clean = place / "clean"
    shutil.copytree(work, clean, ignore=shutil.ignore_patterns("dist", ".rebuild-trace"))
    fresh = cli(clean, "build")
    output_names = statuses(fresh)
    identical = all((clean / "dist" / n).read_bytes() == (work / "dist" / n).read_bytes() for n in output_names)
    after_hash = audit(work)
    assert identical and before_hash != after_hash == audit(clean)
    return {"first_build": statuses(first), "unchanged_build": statuses(repeat),
            "format_only_edit": whitespace["targets"], "preserved_mtime_edit": incremental["targets"],
            "zip_before_edit": before_hash, "zip_after_edit": after_hash, "checked_outputs": sorted(output_names),
            "explain_matches_build": True, "incremental_equals_clean_bytes": identical,
            "recipient_verified_zip_contents_and_checksums": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", type=Path, help="write into a new directory and keep both builds")
    args = parser.parse_args()
    if args.keep:
        args.keep.mkdir(parents=True)
        result = replay(args.keep.resolve())
    else:
        with tempfile.TemporaryDirectory() as temp:
            result = replay(Path(temp))
    print(json.dumps(result, indent=2, ensure_ascii=False))
