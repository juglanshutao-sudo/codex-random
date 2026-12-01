"""Recreate the small inventory pair used by the offline tutorial."""

from pathlib import Path
import zlib

HERE = Path(__file__).parent


def encode(project, version, rows):
    header = (
        f"# Sphinx inventory version 2\n# Project: {project}\n# Version: {version}\n"
        "# The remainder of this file is compressed using zlib.\n"
    ).encode()
    payload = "".join(f"{row}\n" for row in rows).encode()
    return header + zlib.compress(payload, level=9)


OLD = [
    "harbor.open py:function 1 api.html#reader -",
    "harbor.open py:class 1 classes.html#$ -",
    "Getting started std:label -1 getting-started.html Guide de démarrage",
    "harbor.save py:function 1 api.html#$ -",
    "harbor.retired py:module 0 legacy.html -",
    "index std:doc -1  Harbor documentation",
]
NEW = [
    "harbor.read py:function 1 api.html#reader -",
    "harbor.open py:class 1 classes.html#harbor.open -",
    "Getting started std:label -1 guide/intro.html Guide de démarrage",
    "harbor.save py:function 1 api.html#harbor.save -",
    "harbor.write py:function 1 api.html#writer -",
    "index std:doc -1  Harbor documentation",
]


if __name__ == "__main__":
    for basename, version, records in [("old", "1.4", OLD), ("new", "2.0", NEW)]:
        (HERE / f"{basename}.inv").write_bytes(encode("Harbor", version, records))
