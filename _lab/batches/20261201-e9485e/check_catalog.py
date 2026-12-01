"""Verify this batch's integration with the tracked project catalogue.

Run at repository root after building and staging the catalogue. Historical
projects are included even if they only carry a README.
"""
import json
import subprocess
from pathlib import Path


def main():
    directory = Path("_lab/catalog/directory.json")
    rows = json.loads(directory.read_text())
    indexed = {r["path"]: r for r in rows}
    assert len(rows) == len(indexed), "duplicate catalogue paths"
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")
    expected = set()
    for file in tracked:
        parts = Path(file).parts
        if len(parts) not in (2, 3) or parts[0].startswith((".", "_")):
            continue
        if len(parts) == 3 and parts[0] != "projects":
            continue
        if parts[-1].lower() in {"project.json", "readme.md"}:
            expected.add("/".join(parts[:-1]))
    assert indexed.keys() == expected, (indexed.keys() ^ expected)
    for row in rows:
        sha = subprocess.check_output(["git", "rev-parse", ":" + row["source"]], text=True).strip()
        assert sha == row["blob"], row["path"]
    print(f"Verified {len(rows)} project paths and source blobs.")


if __name__ == "__main__":
    main()
