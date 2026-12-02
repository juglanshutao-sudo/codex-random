"""Publish the two CSVs as one immutable POSIX snapshot."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

NAMES = ('trials.csv', 'summary.csv')


def save_snapshot(store, data, config):
    hashes = {name: sha256(data[name]).hexdigest() for name in NAMES}
    manifest = json.dumps({'config': config, 'sha256': hashes}, indent=2,
                          sort_keys=True).encode('utf-8') + b'\n'
    directory = store / sha256(manifest).hexdigest()
    if not directory.exists():
        with TemporaryDirectory(dir=store) as tmp:
            staging = Path(tmp) / 'run'
            staging.mkdir()
            for name, contents in data.items():
                (staging / name).write_bytes(contents)
            (staging / 'run.json').write_bytes(manifest)
            staging.rename(directory)
    return directory


def link_replace(path, target):
    with TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / 'link'
        staged.symlink_to(target)
        staged.replace(path)


def switch_current(store, snapshot):
    link_replace(store / 'current', snapshot.name)


def publish(out, tables, config):
    import fcntl
    from io import StringIO

    out.mkdir(parents=True, exist_ok=True)
    data = {}
    for name, rows in zip(NAMES, tables):
        buffer = StringIO(newline='')
        writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        data[name] = buffer.getvalue().encode('utf-8')

    # The lock covers migration of regular V1 files as well as competing writers.
    descriptor = os.open(out, os.O_RDONLY)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        store = out / '.stockout'
        aliases = {name: Path('.stockout/current') / name for name in NAMES}
        existing = {}
        for name, alias in aliases.items():
            path = out / name
            if path.is_symlink():
                if path.readlink() != alias:
                    raise ValueError(f"unexpected output link: {path}")
                if path.exists():
                    existing[name] = path.read_bytes()
            elif path.is_file():
                existing[name] = path.read_bytes()
            elif path.exists():
                raise ValueError(f"expected a CSV file: {path}")
        if len(existing) == 1:
            raise ValueError("incomplete prior CSV pair; choose a fresh output directory")

        store.mkdir(exist_ok=True)
        snapshot = save_snapshot(store, data, config)
        if existing and not (store / 'current').exists():
            # When migrating a V1 pair, both aliases initially serve identical old bytes.
            switch_current(store, save_snapshot(store, existing, {'format': 'legacy CSV pair'}))
        for name, alias in aliases.items():
            if not (out / name).is_symlink():
                link_replace(out / name, alias)
        switch_current(store, snapshot)
        return snapshot
    finally:
        os.close(descriptor)
