"""Export spans and verify or rebuild an offline delivery."""
import hashlib
import json
import os
import re
import shutil
import struct
import tempfile
from collections import defaultdict
from pathlib import Path

from pcm import Invalid, chunks, inspect, writer
from sheet import POLICIES, output_name


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def from_source(disc, row, offset=0, count=None):
    return chunks(disc.sources.get(row["source"]), (row["source_start"] or 0)+offset,
                  row["frames"]-offset if count is None else count)


def first_difference(left, right):
    byte = next(i for i, (a, b) in enumerate(zip(left, right)) if a != b)
    sample = byte // 2
    return (sample // 2, "LR"[sample % 2], struct.unpack_from("<h", left, 2*sample)[0],
            struct.unpack_from("<h", right, 2*sample)[0])


def export(disc, target):
    target.mkdir()
    try:
        # Each per-output file is written once. Grouping also supports the lead-in file.
        groups = defaultdict(list)
        for row in disc.ledger["spans"]:
            groups[row["output"]].append(row)
        disc_hash = hashlib.sha256()
        hashes = {}
        for name, rows in groups.items():
            digest = hashlib.sha256()
            with writer(str(target / name)) as out:
                for row in rows:
                    for data in from_source(disc, row):
                        out.writeframesraw(data)
                        digest.update(data)
                        disc_hash.update(data)
            hashes[name] = digest.hexdigest()
        # Output groups are contiguous in disc order under all supported policies.
        manifest = {**disc.ledger, "pcm_sha256": disc_hash.hexdigest(), "output_sha256": hashes}
        (target / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    except BaseException:
        shutil.rmtree(target)
        raise
    return manifest


def checked_manifest(directory):
    data = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != "index00/1" or data.get("policy") not in POLICIES:
        raise Invalid("unrecognized delivery manifest")
    rows = data.get("spans")
    if not isinstance(rows, list) or not rows:
        raise Invalid("missing manifest spans")
    pos, sizes = 0, {}
    for row in rows:
        if not isinstance(row, dict):
            raise Invalid("invalid manifest span")
        track, role, frames = row.get("track"), row.get("role"), row.get("frames")
        if type(track) != int or not 1 <= track <= 99 or role not in ("program", "recorded-pregap", "synthetic-pregap"):
            raise Invalid("invalid track or role")
        if type(frames) != int or frames <= 0 or row.get("disc_start") != pos:
            raise Invalid("invalid disc span extent")
        name = output_name(track, role, data["policy"])
        if row.get("output") != name or row.get("output_start") != sizes.get(name, 0):
            raise Invalid("invalid output attribution or extent")
        pos += frames
        sizes[name] = sizes.get(name, 0)+frames
    hashes = data.get("output_sha256")
    if pos != data.get("frames") or sizes != data.get("output_frames"):
        raise Invalid("manifest length disagrees with spans")
    if not isinstance(hashes, dict) or set(hashes) != set(sizes):
        raise Invalid("invalid output hash inventory")
    for digest in [data.get("pcm_sha256"), *hashes.values()]:
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise Invalid("invalid SHA-256")
    return data


def delivery_files(directory, manifest):
    files = {}
    for name, length in manifest["output_frames"].items():
        path = directory / name
        if path.is_symlink():
            raise Invalid(f"{name}: symlink outside portable delivery profile")
        files[name] = inspect(path)
        if files[name].frames != length:
            raise Invalid(f"{name}: expected {length} frames, found {files[name].frames}")
    return files


def check_audio(directory, manifest, disc=None, out=None):
    files = delivery_files(directory, manifest)
    hashes = {name: hashlib.sha256() for name in files}
    total = hashlib.sha256()
    for row in manifest["spans"]:
        name = row["output"]
        actual = chunks(files[name], row["output_start"], row["frames"])
        expected = from_source(disc, row) if disc else None
        offset = 0
        for data in actual:
            if expected:
                ref = next(expected)
                if ref != data:
                    frame, channel, a, b = first_difference(ref, data)
                    frame += offset
                    raise Invalid(f"PCM mismatch at disc {row['disc_start']+frame}, {name} "
                                  f"frame {row['output_start']+frame}, channel {channel}: expected {a}, found {b}")
            hashes[name].update(data)
            total.update(data)
            if out:
                out.writeframesraw(data)
            offset += len(data)//4
    for name, digest in hashes.items():
        if digest.hexdigest() != manifest["output_sha256"][name]:
            raise Invalid(f"{name}: PCM SHA-256 mismatch")
    if total.hexdigest() != manifest["pcm_sha256"]:
        raise Invalid("disc PCM SHA-256 mismatch")
    return total.hexdigest()


def verify(disc, directory, manifest):
    if any(manifest.get(key) != value for key, value in disc.ledger.items()):
        raise Invalid("source ledger disagrees with delivery manifest")
    return check_audio(directory, manifest, disc=disc)


def rebuild(directory, target):
    manifest = checked_manifest(directory)
    if target.exists():
        raise Invalid(f"output already exists: {target}")
    with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        with writer(tmp) as out:
            digest = check_audio(directory, manifest, out=out)
        tmp.flush()
        os.link(tmp.name, target)
    return digest
