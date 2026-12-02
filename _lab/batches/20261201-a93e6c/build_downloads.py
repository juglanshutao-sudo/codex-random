"""Package the browser editions with reproducible paths and timestamps."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def build(project, patterns, archive):
    files = set()
    for pattern in patterns:
        matches = {p for p in project.glob(pattern) if p.is_file()}
        if not matches:
            raise ValueError(f"{project.name}: input pattern {pattern!r} matched no files")
        files.update(matches)
    if project / "index.html" not in files:
        raise ValueError(f"{project.name}: missing browser entry point")
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as out:
        for source in sorted(files):
            rel = source.relative_to(project).as_posix()
            entry = ZipInfo(rel, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            out.writestr(entry, source.read_bytes())
    with ZipFile(archive) as saved:
        for source in files:
            assert saved.read(source.relative_to(project).as_posix()) == source.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    inventory = json.loads((BATCH / "downloads.json").read_text(encoding="utf-8"))
    dest = BATCH / "downloads"
    if not args.check:
        dest.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=None if args.check else dest) as temp:
        for name, patterns in sorted(inventory.items()):
            archive = Path(temp) / (name.split("--")[0] + ".zip")
            build(ROOT / name, patterns, archive)
            deliverable = dest / archive.name
            if args.check:
                if not deliverable.is_file() or deliverable.read_bytes() != archive.read_bytes():
                    raise SystemExit(f"stale download: {deliverable}")
            else:
                archive.replace(deliverable)
            print(deliverable.name, deliverable.stat().st_size)


if __name__ == "__main__":
    main()
