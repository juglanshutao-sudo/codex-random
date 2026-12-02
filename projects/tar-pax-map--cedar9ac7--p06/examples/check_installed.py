"""Reproduce the KiCad resources check without unpacking archive members."""
import argparse
import gzip
import hashlib
from pathlib import Path
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tar_map import inspect

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("gzip_tar", nargs="?", default="/usr/share/kicad/resources/images.tar.gz")
args = p.parse_args()
with tempfile.TemporaryFile() as archive:
    digest = hashlib.sha256()
    with gzip.open(args.gzip_tar, "rb") as compressed:
        while data := compressed.read(1 << 20):
            archive.write(data)
            digest.update(data)
    report = inspect(archive)
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r:") as reference:
        for m, ref in zip(report["members"], reference, strict=True):
            path = m["attributes"]["path"]["value"]
            if m["kind"] == "directory":
                path = path.rstrip("/")
            assert (path, m["body"], m["body_size"]) == (ref.name, ref.offset_data, ref.size)
    print(digest.hexdigest(), report["archive_bytes"], "bytes", len(report["members"]), "matched members", len(report["segments"]), "segments")
