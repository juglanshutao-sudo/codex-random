"""Black-box acceptance probes for the atlas batch; all outputs use a new temporary directory."""
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[4]


def cli(directory, script, *args, succeeds=True):
    cmd = [sys.executable, "-B", str(directory / script), *map(str, args)]
    run = subprocess.run(cmd, capture_output=True, text=True)
    if (run.returncode == 0) != succeeds:
        raise AssertionError(f"{cmd}: {run.returncode}\n{run.stdout}\n{run.stderr}")
    return run.stdout if succeeds else run.stderr


def interval(directory, temp):
    raw = bytes((i * i + 29 * i + 7) % 37 for i in range(273))
    source, archive, restored = (temp / f for f in ("raw", "arc", "copy"))
    source.write_bytes(raw)
    cli(directory, "press.py", "pack", source, archive)
    cli(directory, "press.py", "unpack", archive, restored)
    assert restored.read_bytes() == raw
    buf = archive.read_bytes()
    _, _, size, bits, alphabet, _ = struct.unpack_from(">4sBIIHI", buf)
    assert size == len(raw)
    payload = buf[19 + 3 * alphabet:-4]
    seen = set()
    checked = 0
    for start in (14, 250):
        out = temp / "events"
        cli(directory, "press.py", "trace", archive, out, "--side", "decoder", "--start", start, "--count", 23)
        events = [json.loads(line) for line in out.read_text().splitlines()]
        symbols = [e for e in events if e["kind"] == "symbol"]
        assert [e["index"] for e in symbols] == list(range(start, start + 23))
        assert bytes(e["byte"] for e in symbols) == raw[start:start+23]
        assert events[-1]["kind"] == ("finish" if start+23 == size else "skip")
        for event in symbols:
            state = event["entry"]
            cursor = state["bit_cursor"]
            for step in event["steps"]:
                read = step["read"]
                assert read["index"] == cursor
                expected = (payload[cursor//8] >> (7-cursor%8)) & 1 if cursor < bits else 0
                assert read["bit"] == expected
                assert (read["source"] == "virtual_zero") == (cursor >= bits)
                seen.add(read["source"])
                checked += 1
                cursor += 1
            assert event["exit"]["bit_cursor"] == cursor
    assert len(seen) == 2
    archive.write_bytes(buf[:-1])
    restored.write_bytes(b"keep previous output")
    cli(directory, "press.py", "unpack", archive, restored, succeeds=False)
    assert restored.read_bytes() == b"keep previous output"
    return dict(bytes=size, bit_reads=checked, physical_payload_bits=bits, read_sources=sorted(seen))


def sprig(directory, temp):
    from PIL import Image

    src, edition = temp / "review.sprig", temp / "edition"
    src.write_text("""title Overlapping plates
paper 30 20 #ffffff
ink blue #164890
ink red #d33315
shape tile M 0 0 L 10 0 L 10 10 L 0 10 Z
shape hole M 0 0 L 8 0 L 8 8 L 0 8 Z M 2 2 L 6 2 L 6 6 L 2 6 Z
start page
rule page 1
  mark tile blue 3 3 0 1 1
  mark hole red 8 4 0 1 1
  mark tile red 28 14 0 1 1
  mark tile blue 45 4 0 1 1
""")
    cli(directory, "sprig.py", src, edition, "--seeds", "771", "--separate")
    records = json.loads((edition / "edition.json").read_text())["plates"][0]
    assert records["page_fit"]["counts"] == dict(inside=2, possible_bleed=1, outside=1)
    outlines = [records["registration_proof"], *records["separations"]]
    colors = {None: ("#ffffff", "#164890", "#d33315"),
              "blue": ("#ffffff", "#000000", "#ffffff"),
              "red": ("#ffffff", "#ffffff", "#000000")}
    points = [(1, 1, 0), (5, 7, 1), (9, 6, 2), (11, 8, 1), (15, 8, 2), (29, 18, 2)]
    for rec in outlines:
        path = edition / rec["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == rec["sha256"]
        bitmap = path.with_suffix(".png")
        subprocess.run(["inkscape", str(path), "--export-dpi=101.6", f"--export-filename={bitmap}"],
                       capture_output=True, check=True)
        with Image.open(bitmap) as im:
            rgb = im.convert("RGB")
            assert rgb.size == (160, 120)
            for x, y, color in points:
                pixel = rgb.getpixel(((x+5)*4, (y+5)*4))
                assert bytes(pixel).hex() == colors[rec.get("ink")][color][1:]
    bad = temp / "too-small"
    cli(directory, "sprig.py", src, bad, "--seeds", "1,2", "--budget", "2", succeeds=False)
    assert not bad.exists()
    return dict(sampled_pixels=18, plate_counts=records["page_fit"]["counts"], seed=771)


def residue(directory, temp):
    cert = temp / "cert.json"
    denominations = (30, 42, 66)
    result = json.loads(cli(directory, "mint.py", "build", *denominations, "--table", "--json", "--save", cert))
    # Independent enumeration by ordinary amount, allowing reuse of any pack size.
    reachable = {0}
    for value in range(1, 400):
        if any(value-coin in reachable for coin in denominations):
            reachable.add(value)
    assert [r["minimum"] for r in result["normalized_residues"]] == [
        min(x//6 for x in reachable if x//6 % 5 == r) for r in range(5)]
    gaps = sorted(set(range(400)) - reachable)
    for k in (1, 7, 21, 70, 107, 147, 184, 301):
        got = json.loads(cli(directory, "mint.py", "kth-gap", cert, k, "--json"))
        assert (got["value"], got["rank_before"], got["rank_through"]) == (gaps[k-1], k-1, k)
    for low, high in ((-14, 0), (-4, 63), (44, 236), (134, 399)):
        got = json.loads(cli(directory, "mint.py", "gaps", cert, low, high, "--json"))
        assert got["count"] == sum(low <= x <= high for x in gaps)
    genus = sum(x % 6 == 0 for x in gaps)
    index = 10**80 + 4
    q, r = divmod(index-genus-1, 5)
    value = 6*q+r+1
    got = json.loads(cli(directory, "mint.py", "kth-gap", cert, index, "--json"))
    assert got["value"] == value
    assert json.loads(cli(directory, "mint.py", "gaps", cert, 0, value, "--json"))["count"] == index
    data = json.loads(cert.read_text())
    data["minima"][1] += 5
    cert.write_text(json.dumps(data))
    cli(directory, "mint.py", "verify", cert, succeeds=False)
    return dict(brute_upper=399, genus_on_lattice=genus, tail_index=str(index), tail_value=str(value))


def rebuild(directory, temp):
    project = temp / "station"
    shutil.copytree(directory / "example", project)
    manifest = project / "build.json"

    def call(action, *targets, succeeds=True):
        return cli(directory, "rebuild.py", action, *targets, "-f", manifest, "--json", succeeds=succeeds)

    call("build")
    dist = project / "dist"
    link = os.readlink(dist)
    full = json.loads(call("trace", "reader-kit.zip"))
    delivered = dist / "reader.txt"
    delivered.write_bytes(b"scribbled")
    config = project / "source/station.json"
    config.write_text('{"inspection":"second shift"}')
    error = call("build", "station.json", succeeds=False)
    assert "reader.txt" in error and os.readlink(dist) == link
    assert json.loads(call("trace", "reader-kit.zip")) == full
    call("build")
    assert os.readlink(dist) != link
    receipt = json.loads(call("trace", "reader-kit.zip"))
    assert receipt != full
    with ZipFile(dist / "reader-kit.zip") as archive:
        for name in ("reader.txt", "station.json", "SHA256SUMS"):
            assert archive.read(name) == (dist / name).read_bytes()
        for line in archive.read("SHA256SUMS").decode().splitlines():
            digest, name = line.split("  ")
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    config.write_text('{"inspection":"later edit"}')
    assert json.loads(call("trace", "reader-kit.zip")) == receipt
    assert "later edit" not in (dist / "station.json").read_text()
    release = temp / "self.zip"
    cli(directory, "release_check.py", "--output", release)
    assert release.read_bytes() == (directory / "evidence/rebuild-trace-source.zip").read_bytes()
    with ZipFile(release) as archived:
        members = len(archived.namelist())
    return dict(zip_sha256=hashlib.sha256(release.read_bytes()).hexdigest(),
                members=members, retained_receipt=True)


if __name__ == "__main__":
    cases = dict(p13=interval, p14=sprig, p15=residue, p16=rebuild)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slots", nargs="*", default=list(cases))
    for slot in parser.parse_args().slots:
        with tempfile.TemporaryDirectory() as work:
            directory, = ROOT.glob(f"*--6e2fc8--{slot}")
            print(slot, json.dumps(cases[slot](directory, Path(work)), ensure_ascii=False))
