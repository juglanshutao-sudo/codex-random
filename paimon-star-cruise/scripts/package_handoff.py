#!/usr/bin/env python3
"""Create or verify a self-contained Windows handoff ZIP (Python 3.10+)."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = "handoff-manifest.json"
FOLDERS = {"assets", "config", "docs", "evidence", "exports", "scripts", "spec", "src", "tests"}
ROOT_FILES = {
    ".gitattributes", ".gitignore", "AGENTS.md", "README.md", "LICENSE",
    "codex_memory.json", "package.json", "package-lock.json", "requirements.txt",
}
SKIP_DIRS = {"work", "node_modules", "__pycache__", "secrets", "credentials"}
SKIP_EXTENSIONS = {".key", ".pem", ".p12", ".pfx", ".jks", ".pyc", ".tmp"}
RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", re.I)


def digest(stream):
    result = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        result.update(chunk)
    return result.hexdigest()


def safe_member(name):
    path = PurePosixPath(name)
    if not name or name != path.as_posix() or path.is_absolute():
        raise ValueError(f"Unsafe archive name: {name!r}")
    for part in path.parts:
        if (part in {".", ".."} or part.endswith((" ", ".")) or RESERVED.match(part)
                or any(ord(c) < 32 or c in '<>:"\\|?*' for c in part)):
            raise ValueError(f"Archive name cannot be extracted on Windows: {name!r}")


def source_files(root):
    for directory, dirs, files in os.walk(root):
        parent = Path(directory)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")
                         and d.lower() not in SKIP_DIRS and (parent != root or d in FOLDERS))
        for subdir in dirs:
            if (parent / subdir).is_symlink():
                raise ValueError(f"Archive source contains a symlink: {parent / subdir}")
        for filename in sorted(files):
            item = parent / filename
            if parent == root and filename not in ROOT_FILES:
                continue
            lower = filename.lower()
            if (filename.startswith(".") and filename not in ROOT_FILES
                    or lower in {"credentials.json", "secrets.json", "token.json", "id_rsa", "id_ed25519"}
                    or item.suffix.lower() in SKIP_EXTENSIONS):
                continue
            if item.is_symlink() or not item.is_file():
                raise ValueError(f"Archive source is not a regular file: {item}")
            yield item


def verify(path):
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        names = [entry.filename for entry in members]
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("Archive contains colliding names")
        for entry in members:
            safe_member(entry.filename)
            if entry.is_dir() or stat.S_ISLNK(entry.external_attr >> 16):
                raise ValueError(f"Archive contains a non-file member: {entry.filename}")
        manifest = json.loads(archive.read(MANIFEST))
        expected = manifest["files"]
        if manifest["schema"] != "miliastra.handoff.v1" or set(names) != set(expected) | {MANIFEST}:
            raise ValueError("Manifest and archive membership differ")
        if MANIFEST in expected:
            raise ValueError("Manifest cannot index itself")
        for name, record in expected.items():
            if archive.getinfo(name).file_size != record["bytes"]:
                raise ValueError(f"Size mismatch: {name}")
            with archive.open(name) as stream:
                if digest(stream) != record["sha256"]:
                    raise ValueError(f"SHA-256 mismatch: {name}")
    return len(expected)


def build(root, directory):
    root, directory = root.resolve(), directory.resolve()
    if directory.is_relative_to(root):
        raise ValueError("Choose a delivery directory outside the source tree")
    directory.mkdir(parents=True, exist_ok=True)
    fd, tmpname = tempfile.mkstemp(prefix=".miliastra-", suffix=".zip", dir=directory)
    os.close(fd)
    tmp = Path(tmpname)
    try:
        records = {}
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for item in source_files(root):
                name = item.relative_to(root).as_posix()
                safe_member(name)
                with item.open("rb") as source:
                    fingerprint = digest(source)
                    source.seek(0)
                    with archive.open(name, "w") as target:
                        shutil.copyfileobj(source, target)
                    records[name] = {"bytes": source.tell(), "sha256": fingerprint}
            if not records:
                raise ValueError("No project files found")
            manifest = {"schema": "miliastra.handoff.v1", "files": records}
            archive.writestr(MANIFEST, json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2))
        count = verify(tmp)
        with tmp.open("rb") as stream:
            sha = digest(stream)
        final = directory / f"miliastra-vibe-rebuild-{sha[:16]}.zip"
        if final.exists():
            with final.open("rb") as stream:
                if digest(stream) != sha:
                    raise ValueError(f"Existing archive differs: {final}")
        else:
            os.replace(tmp, final)
        final.with_suffix(".zip.sha256").write_text(f"{sha}  {final.name}\n", encoding="ascii")
        return {"path": str(final), "files_verified": count, "bytes": final.stat().st_size, "sha256": sha}
    finally:
        tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT.parent / "delivery")
    parser.add_argument("--verify", type=Path, metavar="ZIP", help="Check all archived file hashes")
    args = parser.parse_args()
    result = ({"path": str(args.verify), "files_verified": verify(args.verify)}
              if args.verify else build(ROOT, args.output_dir))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
