"""Canonical checksummed JSON inside reproducible gzip; atomic local saving."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
import zlib

from .search import CheckpointError, canonical_json, restore_payload

FORMAT = 'interlock-forge/checkpoint'
FORMAT_VERSION = 1


def encode_checkpoint(body):
    digest = hashlib.sha256(canonical_json(body)).hexdigest()
    envelope = {'format': FORMAT, 'format_version': FORMAT_VERSION,
                'body_sha256': digest, 'body': body}
    raw = canonical_json(envelope)
    buffer = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=buffer, mode='wb', compresslevel=9, mtime=0) as stream:
        stream.write(raw)
    return buffer.getvalue(), {'body_sha256': digest, 'uncompressed_bytes': len(raw)}


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise CheckpointError('duplicate JSON object key')
        out[key] = value
    return out


def _bad_number(value):
    raise CheckpointError('non-finite JSON number: ' + value)


def load_checkpoint(path, recipe=None, *, expected_config=None, max_raw_bytes=512 * 1024 * 1024):
    if type(max_raw_bytes) is not int or max_raw_bytes < 1:
        raise CheckpointError('max_raw_bytes must be a positive integer')
    path = Path(path)
    packed = path.read_bytes()
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(packed), mode='rb') as stream:
            raw = stream.read(max_raw_bytes + 1)
        if len(raw) > max_raw_bytes:
            raise CheckpointError('checkpoint exceeds decompression allowance; explicitly increase max_raw_bytes/--checkpoint-max-mib')
        envelope = json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_object, parse_constant=_bad_number)
    except (OSError, EOFError, zlib.error, UnicodeError, json.JSONDecodeError) as exc:
        raise CheckpointError('damaged or truncated checkpoint: ' + str(exc)) from exc
    if not isinstance(envelope, dict) or set(envelope) != {'format', 'format_version', 'body_sha256', 'body'} or envelope['format'] != FORMAT or type(envelope['format_version']) is not int or envelope['format_version'] != FORMAT_VERSION:
        raise CheckpointError('incompatible checkpoint format/version')
    actual = hashlib.sha256(canonical_json(envelope['body'])).hexdigest()
    if envelope['body_sha256'] != actual:
        raise CheckpointError('checkpoint checksum mismatch')
    try:
        session = restore_payload(envelope['body'], recipe, expected_config)
    except CheckpointError:
        raise
    except (ValueError, TypeError, KeyError, IndexError, OverflowError) as exc:
        raise CheckpointError('invalid checkpoint structure: ' + str(exc)) from exc
    session.loaded_path = path.resolve()
    session.loaded_file_sha256 = hashlib.sha256(packed).hexdigest()
    return session


def save_checkpoint(session, path):
    started = time.monotonic()
    path = Path(path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    packed, metadata = encode_checkpoint(session.payload())
    digest = hashlib.sha256(packed).hexdigest()
    lock = path.with_name('.' + path.name + '.lock')
    try:
        descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise CheckpointError('checkpoint writer lock exists; another writer is active, or a terminated writer left ' + str(lock)) from exc
    temp = None
    try:
        with os.fdopen(descriptor, 'w') as handle:
            handle.write(str(os.getpid()))
        existing = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        if path == session.loaded_path:
            if existing != session.loaded_file_sha256:
                raise CheckpointError('checkpoint changed since loading; save this branch to a new path')
        elif existing is not None and existing != digest:
            raise CheckpointError('refusing to overwrite an unrelated checkpoint; choose a new path')
        with tempfile.NamedTemporaryFile('wb', dir=path.parent, prefix='.' + path.name + '.', suffix='.tmp', delete=False) as handle:
            temp = Path(handle.name)
            handle.write(packed); handle.flush(); os.fsync(handle.fileno())
        os.replace(temp, path)
        session.loaded_path = path
        session.loaded_file_sha256 = digest
    finally:
        if temp is not None and temp.exists():temp.unlink()
        lock.unlink()
    return {**metadata, 'path': str(path), 'bytes': len(packed), 'sha256': digest,
            'save_seconds': round(time.monotonic() - started, 6),
            'integrity_scope': 'accidental corruption detection, not authentication or proof against deliberately resealed false search history'}
