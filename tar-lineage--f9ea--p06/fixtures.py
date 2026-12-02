"""Create deterministic, original tar/gzip archives from literal descriptions."""
import argparse
import gzip
import io
import tarfile
from pathlib import Path


def archive(members):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.PAX_FORMAT) as tape:
        for path, kind, data in members:
            header = tarfile.TarInfo(path)
            header.mode = 0o755 if kind == "dir" else 0o644
            header.type = {"dir": tarfile.DIRTYPE, "file": tarfile.REGTYPE,
                           "symlink": tarfile.SYMTYPE, "hardlink": tarfile.LNKTYPE}[kind]
            if kind == "file":
                payload = data.encode()
                header.size = len(payload)
                tape.addfile(header, io.BytesIO(payload))
            else:
                if kind.endswith("link"):
                    header.linkname = data
                tape.addfile(header)
    return buffer.getvalue()


LAYERS = [
    ("01-base.tar.gz", [
        ("./etc/app.conf", "file", "theme=gray\n"), ("./bin/tool", "file", "v1\n"),
        ("./share/cache/en/list", "file", "spring\n"), ("./share/cache-old", "file", "keep\n"),
        ("./current", "symlink", "/bin/tool")]),
    ("02-update.tar.gz", [
        ("share/cache/fr/list", "file", "été\n"), ("bin/tool", "file", "v2\n"),
        ("etc/.wh.app.conf", "file", ""), ("share/cache/.wh..wh..opq", "file", "")]),
    ("03-local.tar.gz", [
        ("etc/app.conf", "file", "theme=ochre\n"), ("share/cache", "file", "retired\n"),
        ("bin/.wh.tool", "file", ""), ("bin/tool", "file", "v3\n")]),
]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    for name, members in LAYERS:
        with (directory / name).open("wb") as output:
            with gzip.GzipFile(filename="", fileobj=output, mode="wb", mtime=0) as zipped:
                zipped.write(archive(members))
