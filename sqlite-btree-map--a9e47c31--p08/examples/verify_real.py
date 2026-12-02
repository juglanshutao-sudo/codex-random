"""Reproduce the installed PROJ verification. The input file must be static."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run(source):
    before = digest(source)
    with tempfile.TemporaryDirectory() as directory:
        copy = Path(directory) / "proj.db"
        shutil.copyfile(source, copy)
        copy.chmod(0o444)
        report_path = Path(directory) / "report.json"
        with report_path.open("wb") as destination:
            subprocess.run([sys.executable, str(ROOT / "btree_map.py"), str(copy),
                            "--verify", "--pages", "--json"], stdout=destination, check=True)
        result = json.loads(report_path.read_bytes())
        pages = result.pop("pages")
        with closing(sqlite3.connect(copy.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
            metadata = dict(db.execute("SELECT key,value FROM metadata WHERE key LIKE '%VERSION%'"))
            expected = db.execute("SELECT count(*), sum(payload), sum(unused) FROM dbstat").fetchone()
            coordinate_objects = db.execute("SELECT count(*) FROM geodetic_crs").fetchone()[0]
        measured = len(pages), sum(p["payload"] for p in pages), sum(p["unused"] for p in pages)
        assert measured == expected and result["dbstat"]["oracle_exceptions"] == []
        assert all(sum(p[k] for k in ("payload", "unused", "structure", "reserved")) ==
                   result["page_size"] for p in pages)
        assert digest(source) == digest(copy) == before
    return dict(input=source.name, input_sha256=before, input_unchanged=True,
                python=platform.python_version(), parser_sha256=digest(ROOT / "btree_map.py"),
                sqlite=sqlite3.sqlite_version, catalog=metadata, geodetic_crs_rows=coordinate_objects,
                physical_bytes=result["file_bytes"], reopened_pages=measured[0],
                payload_bytes=measured[1], unused_bytes=measured[2], trees=len(result["trees"]),
                allocation=result["allocation"], largest_trees=result["trees"][:5],
                dbstat=result["dbstat"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("proj_database", type=Path, nargs="?", default=Path("/usr/share/proj/proj.db"))
    print(json.dumps(run(p.parse_args().proj_database.resolve()), indent=2))
