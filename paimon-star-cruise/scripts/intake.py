"""Read a level brief and hash input assets without editing or extracting them."""
import argparse
import hashlib
import json
import stat
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

MAX_FILES = 10000
MAX_BYTES = 1024 ** 3


def descriptor(name, stream, size):
    checksum = hashlib.sha256()
    for block in iter(lambda: stream.read(1 << 20), b''):
        checksum.update(block)
    return dict(path=name, bytes=size, sha256=checksum.hexdigest(),
                compatibility='pending_editor_verification')


def assets(source):
    if source is None:
        return []
    if source.is_symlink():
        raise ValueError('Choose a regular file or directory')
    rows = []
    total = 0
    if source.is_dir():
        for file in sorted(source.rglob('*')):
            if file.is_symlink():
                raise ValueError(f'Symlink in input: {file}')
            if file.is_file():
                size = file.stat().st_size
                total += size
                if total > MAX_BYTES or len(rows) >= MAX_FILES:
                    raise ValueError('Resource pack exceeds intake limit')
                with file.open('rb') as stream:
                    rows.append(descriptor(file.relative_to(source).as_posix(), stream, size))
    elif source.suffix.lower() == '.zip':
        seen = set()
        with ZipFile(source) as archive:
            for entry in archive.infolist():
                path = PurePosixPath(entry.filename.replace('\\', '/'))
                if path.is_absolute() or '..' in path.parts or ':' in str(path) or stat.S_ISLNK(entry.external_attr >> 16):
                    raise ValueError(f'Invalid archive path: {path}')
                if entry.is_dir():
                    continue
                total += entry.file_size
                if total > MAX_BYTES or len(rows) >= MAX_FILES or str(path).casefold() in seen:
                    raise ValueError('Excessive or duplicate archive entry')
                seen.add(str(path).casefold())
                with archive.open(entry) as stream:
                    rows.append(descriptor(str(path), stream, entry.file_size))
    else:
        raise ValueError('Expected an asset directory or ZIP')
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--brief-file', required=True, type=Path)
    parser.add_argument('--assets', type=Path)
    options = parser.parse_args()
    print(json.dumps({'brief': options.brief_file.read_text(encoding='utf-8-sig'),
                      'assets': assets(options.assets)}, ensure_ascii=False, indent=2))
