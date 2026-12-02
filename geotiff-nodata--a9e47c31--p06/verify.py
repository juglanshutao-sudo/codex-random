"""Verify a saved Seam Ledger bundle and, optionally, the original ordered input tiles."""
import argparse
import hashlib
import json
from pathlib import Path

from seam import GridError, checksum, projection


def verify(folder, inputs):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("schema") != 2:
        raise GridError("manifest has no supported output checksums (requires schema 2)")
    names = {"dem.asc", "source.asc", "coverage.asc", "conflicts.csv"}
    status = manifest.get("projection")
    if status == "provided":
        names.update({"dem.prj", "source.prj", "coverage.prj"})
    elif status != "unspecified":
        raise GridError("invalid projection status in manifest")
    for name in ("dem", "source", "coverage"):
        raw = projection(folder / f"{name}.asc")
        if (raw is None) != (status == "unspecified"):
            raise GridError(f"{name}.prj: projection status differs from manifest")
    outputs = manifest.get("files_sha256")
    if not isinstance(outputs, dict) or set(outputs) != names:
        raise GridError("output checksum list in manifest is incomplete or unexpected")
    for name in sorted(names):
        if checksum(folder / name) != outputs[name]:
            raise GridError(f"{name}: SHA-256 differs from manifest")
    if inputs:
        sources = manifest.get("sources")
        if not isinstance(sources, list) or len(inputs) != len(sources):
            raise GridError("supply every original source, in merge order")
        for i, (path, row) in enumerate(zip(inputs, sources), 1):
            if not isinstance(row, dict) or row.get("id") != i or checksum(path) != row.get("sha256"):
                raise GridError(f"source {i} ({path}): input bytes differ from manifest")
            raw = projection(path)
            digest = hashlib.sha256(raw).hexdigest() if raw is not None else None
            if digest != outputs.get("dem.prj"):
                raise GridError(f"source {i} ({path}): projection differs from mosaic")
    return len(names)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("source", nargs="*", type=Path, help="optional original files in merge order")
    args = parser.parse_args()
    try:
        count = verify(args.bundle, args.source)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"verify: {exc}\n")
    print(f"Verified {count} output files and {len(args.source)} supplied source files.")


if __name__ == "__main__":
    main()
