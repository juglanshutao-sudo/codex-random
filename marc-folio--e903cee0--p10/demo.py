"""Run the catalog editor's workflow on the distributed source record in a tempdir."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def run(*args, expected=0):
    result = subprocess.run([sys.executable, str(ROOT / "folio.py"), *map(str, args)],
                            capture_output=True)
    if result.returncode != expected:
        raise RuntimeError(f"{args[0]} returned {result.returncode}: {result.stderr!r}")
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def demo(folder):
    source = ROOT / "examples/tournier.mrc"
    original = source.read_bytes()
    editable = folder / "editable.jsonl"
    run("decode", source, editable)
    rebuilt = folder / "rebuilt.mrc"
    run("encode", editable, rebuilt)
    assert original == rebuilt.read_bytes()

    # Apply a local catalog update to the *fifth* subject heading.
    record = json.loads(editable.read_text(encoding="utf-8"))
    headings = [f for f in record["fields"] if f["tag"] == "650"]
    before = [f["subfields"][0][1] for f in headings]
    headings[4]["subfields"].append(["9", "révision locale"])
    editable.write_text(json.dumps(record, ensure_ascii=False)+"\n", encoding="utf-8")
    amended = folder / "edited.mrc"
    run("encode", editable, amended)
    assert json.loads(run("decode", amended, "-").stdout) == record | {
        "leader": amended.read_bytes()[:24].decode()
    }
    layout = json.loads(run("inspect", amended).stdout)
    # Deliberate damage: a valid first field pointer moves into the next field.
    corrupt = bytearray(original)
    corrupt[31:36] = b"00001"
    stream = folder / "damaged.mrc"
    stream.write_bytes(original + corrupt + amended.read_bytes())
    views = [json.loads(row) for row in run("inspect", stream, expected=1).stdout.splitlines()]
    output = folder / "survivors.jsonl"
    run("decode", "--salvage", stream, output, expected=1)
    assert [v["status"] for v in views] == ["ok", "damaged", "ok"]
    assert len(output.read_bytes().splitlines()) == 2
    return dict(source_sha256=digest(original), rebuilt_sha256=digest(rebuilt.read_bytes()),
                subjects=before, edited_heading=headings[4], original_bytes=len(original),
                edited_bytes=layout["length"], edited_base=layout["base"],
                field_after_edited_heading=next(f for f in layout["fields"] if f["tag"] == "730"),
                damaged_stream=[{k: v for k, v in row.items() if k not in ("fields", "data_start", "base", "length")}
                                for row in views], recovered_records=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="create a new directory for all demo files")
    args = parser.parse_args()
    if args.out is None:
        with tempfile.TemporaryDirectory() as path:
            result = demo(Path(path))
    else:
        args.out.mkdir(parents=True)
        result = demo(args.out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
