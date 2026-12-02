"""Export spans and verify or rebuild an offline delivery."""
import hashlib
import json
import os
import shutil
import struct
import tempfile
from collections import defaultdict

from pcm import Invalid, chunks, inspect, writer
from manifest import checked_manifest, same_json
from sheet import Disc


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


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
                    for data in disc.read_span(row):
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


def delivery_files(directory, manifest):
    expected = set(manifest["output_frames"]) | {"manifest.json"}
    sidecars = {".txt", ".md", ".json", ".csv", ".log", ".sha256", ".jpg", ".jpeg", ".png"}
    for path in sorted(directory.iterdir()):
        if path.is_symlink() or not path.is_file():
            raise Invalid(f"unexpected delivery entry: {path.name}")
        if path.name not in expected:
            if path.suffix.lower() not in sidecars:
                raise Invalid(f"unexpected delivery file: {path.name}")
            with path.open("rb") as sidecar:
                header = sidecar.read(12)
            if header[:4] in (b"RIFF", b"RIFX", b"RF64") and header[8:12] == b"WAVE":
                raise Invalid(f"unexpected WAVE among delivery sidecars: {path.name}")
    files = {}
    for name, length in manifest["output_frames"].items():
        path = directory / name
        if path.is_symlink():
            raise Invalid(f"{name}: symlink outside portable delivery profile")
        files[name] = inspect(path)
        if files[name].frames != length:
            raise Invalid(f"{name}: expected {length} frames, found {files[name].frames}")
    return files


def check_audio(files, manifest, disc=None, out=None):
    hashes = {name: hashlib.sha256() for name in files}
    total = hashlib.sha256()
    for row in manifest["spans"]:
        name = row["output"]
        actual = chunks(files[name], row["output_start"], row["frames"])
        expected = disc.read_span(row) if disc else None
        offset = 0
        for data in actual:
            if expected:
                ref = next(expected)
                if ref != data:
                    frame, channel, a, b = first_difference(ref, data)
                    frame += offset
                    raise Invalid(f"PCM mismatch at disc {row['disc_start']+frame}, {name} "
                                  f"frame {row['output_start']+frame}, channel {channel}: expected {a}, found {b}")
            if row["role"] == "synthetic-pregap" and data != bytes(len(data)):
                raise Invalid(f"{name}: nonzero PCM in declared synthetic pregap")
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
    if any(not same_json(value, manifest.get(key)) for key, value in disc.ledger.items()):
        raise Invalid("source ledger disagrees with delivery manifest")
    return check_audio(delivery_files(directory, manifest), manifest, disc=disc)


def open_delivery(directory):
    manifest = checked_manifest(directory)
    files = delivery_files(directory, manifest)
    check_audio(files, manifest)
    return Disc({}, manifest, outputs=files)


def rebuild(directory, target):
    manifest = checked_manifest(directory)
    if target.parent.resolve().is_relative_to(directory.resolve()):
        raise Invalid("choose a reconstruction path outside the delivery directory")
    if target.exists():
        raise Invalid(f"output already exists: {target}")
    with tempfile.NamedTemporaryFile(dir=target.parent) as tmp:
        with writer(tmp) as out:
            digest = check_audio(delivery_files(directory, manifest), manifest, out=out)
        tmp.flush()
        os.link(tmp.name, target)
    return digest
