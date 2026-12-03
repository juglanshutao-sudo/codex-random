"""Build and independently reopen portable SFZ archives using Python's standard library."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import zipfile

from sfzdeps import PackError, analyze, collision_message, portable_key, valid_component


FORMAT = "sfz-portpack/1"


def serialize(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def fingerprint(path):
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
            size += len(block)
    return {"bytes": size, "sha256": digest.hexdigest()}


def inventory(root, entry):
    root = Path(root)
    found = analyze(root, entry)
    files = [{"path": name, "roles": sorted(found.roles[name]), **fingerprint(root / name)}
             for name in sorted(found.roles)]
    references = [
        {"source": source, "line": line, "opcode": op, "target": target}
        for source, line, op, target in sorted(found.references)
    ]
    return {"format": FORMAT, "entry": found.entry, "directories": sorted(found.directories),
            "files": files, "references": references}


def zip_info(name, directory=False):
    info = zipfile.ZipInfo(name)
    info.create_system = 3
    info.external_attr = ((stat.S_IFDIR | 0o755) << 16 | 0x10 if directory
                          else (stat.S_IFREG | 0o644) << 16)
    info.compress_type = zipfile.ZIP_STORED if directory else zipfile.ZIP_DEFLATED
    return info


def write_archive(path, root, manifest):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(zip_info("manifest.json"), serialize(manifest).encode("utf-8"))
        for name in manifest["directories"]:
            archive.writestr(zip_info("library/" + name + "/", directory=True), b"")
        for row in manifest["files"]:
            info = zip_info("library/" + row["path"])
            with (root / row["path"]).open("rb") as source, archive.open(info, "w", force_zip64=True) as packed:
                shutil.copyfileobj(source, packed)


def referencing_sources(manifest, name):
    sources = set()
    for ref in manifest.get("references", []):
        if isinstance(ref, dict):
            target = ref.get("target")
            if isinstance(target, str) and (target == name or target.startswith(name + "/")):
                sources.add(f"{ref.get('source')}:{ref.get('line')}")
    return sources


def unpack_members(archive, root, manifest):
    seen = set()
    actual_files, actual_dirs = set(), set()
    spellings = {}
    for info in archive.infolist():
        name = info.filename
        if name in seen:
            raise PackError(f"duplicate ZIP member {name!r}")
        seen.add(name)
        mode = stat.S_IFMT(info.external_attr >> 16)
        if info.flag_bits & 1 or mode not in (0, stat.S_IFREG, stat.S_IFDIR):
            raise PackError(f"unsupported ZIP member {name!r}")
        if (mode == stat.S_IFDIR and not info.is_dir()) or (mode == stat.S_IFREG and info.is_dir()):
            raise PackError(f"inconsistent ZIP member type {name!r}")
        if info.is_dir() and info.file_size:
            raise PackError(f"non-empty directory member {name!r}")
        if name == "manifest.json":
            continue
        if not name.startswith("library/"):
            raise PackError(f"unexpected ZIP member {name!r}")
        relative = name[len("library/"):]
        if info.is_dir():
            relative = relative[:-1]
        parts = relative.split("/")
        if not all(valid_component(part) for part in parts):
            raise PackError(f"invalid ZIP path {name!r}")
        for i in range(1, len(parts) + 1):
            component_path = "/".join(parts[:i])
            key = tuple(portable_key(part) for part in parts[:i])
            previous = spellings.setdefault(key, component_path)
            if previous != component_path:
                variants = {p: referencing_sources(manifest, p) for p in (previous, component_path)}
                raise PackError("ZIP " + collision_message(variants))
        target = root.joinpath(*parts)
        if info.is_dir():
            actual_dirs.add(relative)
            target.mkdir(parents=True, exist_ok=True)
        else:
            actual_files.add(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("xb") as dest:
                shutil.copyfileobj(source, dest)
    if "manifest.json" not in seen:
        raise PackError("ZIP is missing manifest.json")
    return actual_files, actual_dirs


def check(package):
    with tempfile.TemporaryDirectory(prefix="sfz-reopen-") as new_root:
        root = Path(new_root)
        with zipfile.ZipFile(package) as archive:
            if "manifest.json" not in archive.namelist():
                raise PackError("ZIP is missing manifest.json")
            try:
                declared = json.loads(archive.read("manifest.json").decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError) as exc:
                raise PackError("invalid UTF-8 JSON in manifest.json") from exc
            if (not isinstance(declared, dict) or declared.get("format") != FORMAT
                    or not isinstance(declared.get("entry"), str) or not isinstance(declared.get("references"), list)):
                raise PackError("unsupported manifest format, missing entry or invalid references")
            members, directories = unpack_members(archive, root, declared)
        computed = inventory(root, declared["entry"])
        expected = {row["path"] for row in computed["files"]}
        if expected != members or set(computed["directories"]) != directories:
            difference = (members ^ expected) | (directories ^ set(computed["directories"]))
            raise PackError(f"ZIP members differ from the dependency closure: {sorted(difference)!r}")
        if computed != declared:
            rows = declared.get("files")
            by_name = {}
            if isinstance(rows, list):
                for record in rows:
                    if isinstance(record, dict) and isinstance(record.get("path"), str):
                        by_name[record["path"]] = record
            for row in computed["files"]:
                if by_name.get(row["path"]) != row:
                    raise PackError(f"manifest mismatch for {row['path']}: size, SHA-256 or roles")
            raise PackError("manifest differs from reopened entry, directories or references")
    return computed


def pack(root, entry, destination):
    root = Path(root)
    destination = Path(destination)
    if os.path.lexists(destination):
        raise PackError(f"output already exists: {destination}")
    document = inventory(root, entry)
    with tempfile.TemporaryDirectory(prefix="sfz-build-") as staging:
        path = Path(staging) / "instrument.zip"
        write_archive(path, root, document)
        check(path)
        with path.open("rb") as source, destination.open("xb") as dest:
            try:
                shutil.copyfileobj(source, dest)
                dest.flush()
            except BaseException:
                dest.close()
                destination.unlink(missing_ok=True)
                raise
    return document
