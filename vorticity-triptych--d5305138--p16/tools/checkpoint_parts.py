"""Lossless transport packaging for complete V3 checkpoint ZIP bytes.

The repository connector has a 16 MiB request-body limit. This utility splits
the original file bytes into smaller Git artifacts; it never changes arrays,
ZIP compression, checkpoint envelopes, or the experiment's state identity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINTS = ROOT / "outputs" / "v3" / "checkpoints"
PART_BYTES = 6 * 1024 * 1024
SCHEMA = "tidal-lossless-checkpoint-parts-1"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def regular(path: Path) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular, non-symlink file: {path}")


def publish_new(path: Path, data: bytes) -> None:
    """Publish our bytes without replacing an existing unrelated file."""
    if path.exists() or path.is_symlink():
        regular(path)
        if path.read_bytes() != data:
            raise ValueError(f"Refusing to replace different existing bytes: {path}")
        return
    with tempfile.NamedTemporaryFile(prefix=".checkpoint-part-", dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    try:
        try:
            os.link(tmp, path)
        except FileExistsError:
            regular(path)
            if path.read_bytes() != data:
                raise ValueError(f"Destination changed during publication: {path}")
    finally:
        tmp.unlink(missing_ok=True)


def pack(source: Path) -> dict:
    regular(source)
    if re.fullmatch(r"pair-[0-9]{4}\.npz", source.name) is None:
        raise ValueError("Only complete named V3 pair checkpoints can be packaged")
    before = source.stat()
    full = hashlib.sha256()
    chunks = []
    size = 0
    with source.open("rb") as stream:
        while block := stream.read(PART_BYTES):
            name = f"{source.name}.part-{len(chunks):03d}.bin"
            publish_new(source.parent / name, block)
            chunks.append({"file": name, "bytes": len(block), "sha256": hashlib.sha256(block).hexdigest()})
            full.update(block)
            size += len(block)
    after = source.stat()
    if not chunks or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise ValueError("Checkpoint was empty or changed while it was being packaged")
    document = {"schema": SCHEMA, "file": source.name, "bytes": size,
                "sha256": full.hexdigest(), "part_bytes": PART_BYTES,
                "representation": "concatenated original NPZ bytes; no numerical or ZIP transformation",
                "parts": chunks}
    manifest = source.with_name(source.name + ".parts.json")
    publish_new(manifest, (json.dumps(document, indent=2) + "\n").encode())
    return {"manifest": str(manifest), "bytes": size, "sha256": full.hexdigest(), "parts": len(chunks)}


def manifest_data(manifest: Path) -> dict:
    regular(manifest)
    if manifest.stat().st_size > 1024 * 1024:
        raise ValueError("Oversized checkpoint parts manifest")
    document = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(document, dict) or document.get("schema") != SCHEMA:
        raise ValueError("Unsupported checkpoint parts schema")
    name = document.get("file")
    if not isinstance(name, str) or re.fullmatch(r"pair-[0-9]{4}\.npz", name) is None:
        raise ValueError("Invalid checkpoint basename")
    if type(document.get("bytes")) is not int or not 0 < document["bytes"] <= 1024 * 1024 * 1024:
        raise ValueError("Invalid checkpoint byte count")
    if document.get("part_bytes") != PART_BYTES or type(document["part_bytes"]) is not int:
        raise ValueError("Unsupported part size")
    if not isinstance(document.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", document["sha256"]) is None:
        raise ValueError("Invalid whole-file SHA256")
    parts = document.get("parts")
    if not isinstance(parts, list) or not 1 <= len(parts) <= 171:
        raise ValueError("Invalid checkpoint part list")
    total = 0
    for index, item in enumerate(parts):
        if not isinstance(item, dict) or item.get("file") != f"{name}.part-{index:03d}.bin":
            raise ValueError("Part paths must be contiguous local basenames")
        if type(item.get("bytes")) is not int or not 0 < item["bytes"] <= PART_BYTES:
            raise ValueError("Invalid part byte count")
        if index < len(parts) - 1 and item["bytes"] != PART_BYTES:
            raise ValueError("Only the final part may be shorter")
        if not isinstance(item.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is None:
            raise ValueError("Invalid part SHA256")
        total += item["bytes"]
    if total != document["bytes"]:
        raise ValueError("Part sizes do not sum to the original file size")
    return document


def stream_verified(manifest: Path, document: dict, output=None) -> None:
    whole = hashlib.sha256()
    total = 0
    for item in document["parts"]:
        part = manifest.parent / item["file"]
        regular(part)
        if part.stat().st_size != item["bytes"]:
            raise ValueError(f"Part size mismatch: {part}")
        actual = hashlib.sha256()
        with part.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                whole.update(block)
                actual.update(block)
                total += len(block)
                if output is not None:
                    output.write(block)
        if actual.hexdigest() != item["sha256"]:
            raise ValueError(f"Part SHA256 mismatch: {part}")
    if total != document["bytes"] or whole.hexdigest() != document["sha256"]:
        raise ValueError("Reassembled original-file integrity mismatch")


def verify(manifest: Path) -> dict:
    document = manifest_data(manifest)
    stream_verified(manifest, document)
    return {"manifest": str(manifest), "verified": True, "sha256": document["sha256"], "bytes": document["bytes"]}


def restore(manifest: Path, output_directory: Path | None = None) -> dict:
    document = manifest_data(manifest)
    directory = manifest.parent if output_directory is None else output_directory
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / document["file"]
    if destination.exists() or destination.is_symlink():
        regular(destination)
        if destination.stat().st_size != document["bytes"] or digest(destination) != document["sha256"]:
            raise ValueError(f"Refusing to replace different existing checkpoint: {destination}")
        stream_verified(manifest, document)
        return {"file": str(destination), "status": "already_present_and_verified", "sha256": document["sha256"]}
    with tempfile.NamedTemporaryFile(prefix=".checkpoint-restore-", dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream_verified(manifest, document, stream)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    try:
        # link is atomic and fails if a foreign destination appeared meanwhile.
        os.link(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return {"file": str(destination), "status": "restored_original_bytes", "sha256": document["sha256"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pack", "verify", "restore"))
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--output-directory", type=Path)
    args = parser.parse_args()
    try:
        if args.action != "restore" and args.output_directory is not None:
            raise ValueError("--output-directory is only meaningful for restore")
        paths = args.paths or sorted(CHECKPOINTS.glob("pair-*.npz" if args.action == "pack" else "pair-*.npz.parts.json"))
        if not paths:
            raise ValueError("No complete checkpoint artifacts were found")
        results = [pack(p) if args.action == "pack" else verify(p) if args.action == "verify" else restore(p, args.output_directory) for p in paths]
        print(json.dumps(results, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"checkpoint parts: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
