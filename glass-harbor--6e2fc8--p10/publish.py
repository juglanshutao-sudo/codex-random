"""Publish a coherent set of generated files, retaining unrelated user files."""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

INDEX = "release-manifest.json"
PENDING = ".glass-harbor-transaction"
MARKER = ".owned-by-glass-harbor"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def product(name):
    return name in ("event-sheet.csv", "parts.pdf") or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.wav", name)


def manifest(path):
    doc = json.loads(path.read_text())
    files = doc.get("files", {})
    if doc.get("format") != "glass-harbor-release/1" or not isinstance(files, dict) or not files:
        raise ValueError(f"unrecognized {INDEX}")
    if not all(product(k) and re.fullmatch("[0-9a-f]{64}", v) for k, v in files.items()):
        raise ValueError(f"invalid filenames or digests in {INDEX}")
    return files


def rollback(dest, pending):
    plan = json.loads((pending / "undo.json").read_text())
    for name, existed in plan.items():
        if not (name == INDEX or product(name)) or type(existed) is not bool:
            raise ValueError("invalid transaction journal")
    for name, existed in plan.items():
        if existed:
            # Preserve the backup for repeat recovery if rollback is interrupted.
            restore = pending / "restore"
            restore.unlink(missing_ok=True)
            os.link(pending / "backup" / name, restore)
            os.replace(restore, dest / name)
        else:
            (dest / name).unlink(missing_ok=True)


@contextlib.contextmanager
def transaction(dest):
    dest.mkdir(parents=True, exist_ok=True)
    fd = os.open(dest, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        pending = dest / PENDING
        if pending.exists():
            # The journal directory has a fixed reserved name. Never purge a
            # user's unrelated colliding directory.
            if pending.is_symlink() or not (pending / "undo.json").is_file():
                raise ValueError(f"{pending} is occupied; choose another output directory")
            if not (pending / "committed").exists():
                rollback(dest, pending)
            shutil.rmtree(pending)
        # A terminated renderer can also leave its staging area. Match both
        # the random directory prefix and our private format marker.
        for orphan in dest.glob(".glass-render-*"):
            mark = orphan / MARKER
            if not orphan.is_symlink() and mark.is_file() and mark.read_text() == "staging/1":
                shutil.rmtree(orphan)
        with tempfile.TemporaryDirectory(prefix=".glass-render-", dir=dest) as staging:
            stage = Path(staging)
            (stage / MARKER).write_text("staging/1")
            yield stage
            files = {p.name: digest(p) for p in sorted(stage.iterdir()) if p.name != MARKER}
            if not files or not all(product(n) for n in files):
                raise ValueError("unexpected release product filenames")
            index = dest / INDEX
            if index.is_symlink():
                raise ValueError(f"reserved name {index} is a symlink")
            old = manifest(index) if index.exists() else {}
            for name in set(files) | set(old):
                path = dest / name
                if path.is_symlink() or (path.exists() and not path.is_file()):
                    raise ValueError(f"protected output name {path}")
                if path.exists() and digest(path) != old.get(name, files.get(name)):
                    raise ValueError(f"existing file differs from the managed output: {path}")
            (stage / INDEX).write_text(json.dumps({"format": "glass-harbor-release/1", "files": files}, indent=2) + "\n")
            names = sorted(set(files) | set(old)) + [INDEX]
            # Finish the whole rollback journal before it becomes visible. A
            # crash before this rename cannot have touched an existing product.
            undo = stage / "journal"
            undo.mkdir()
            (undo / "backup").mkdir()
            plan = {name: (dest / name).exists() for name in names}
            for name, existed in plan.items():
                if existed:
                    os.link(dest / name, undo / "backup" / name)
            (undo / "undo.json").write_text(json.dumps(plan))
            undo.rename(pending)
            try:
                for name in names:
                    new = stage / name
                    if new.exists():
                        os.replace(new, dest / name)
                    else:
                        (dest / name).unlink(missing_ok=True)
                (pending / "committed").touch()
            except BaseException:
                # If rollback itself fails, retain the journal for the next run.
                rollback(dest, pending)
                shutil.rmtree(pending)
                raise
            else:
                shutil.rmtree(pending)
    finally:
        os.close(fd)
