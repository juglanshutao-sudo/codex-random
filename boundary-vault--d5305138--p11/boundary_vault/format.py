"""Strict format validation; no filesystem operations."""
import hashlib
import json
import re

from .chunker import validate_params
from .errors import IntegrityError, VaultError
from .fs import safe_name

HASH = re.compile(r'[0-9a-f]{64}\Z')
MAX_TREE = 32 * 1024 * 1024
MAX_PATH_BYTES = 4096


def validate_path_length(path):
    """One byte-based constraint for complete paths, including file leaves."""
    length = len(path.encode('utf-8'))
    if length > MAX_PATH_BYTES:
        raise IntegrityError(f'snapshot path exceeds {MAX_PATH_BYTES} bytes')
    return length


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')


def decode(data, context):
    def pairs(items):
        output = {}
        for key, value in items:
            if key in output:
                raise ValueError('duplicate JSON field: ' + key)
            output[key] = value
        return output
    try:
        value = json.loads(data.decode('utf-8'), object_pairs_hook=pairs,
                           parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))
        if canonical(value) != data:
            raise ValueError('metadata is not canonical JSON')
        return value
    except (ValueError, UnicodeError, TypeError, RecursionError) as exc:
        raise IntegrityError(f'invalid {context} JSON: {exc}') from exc


def fields(value, names, context):
    if not isinstance(value, dict) or set(value) != set(names):
        raise IntegrityError(f'invalid {context} fields')


def integer(value, minimum, maximum, context):
    if type(value) is not int or not minimum <= value <= maximum:
        raise IntegrityError(f'invalid {context} integer')


def valid_hash(value):
    if not isinstance(value, str) or not HASH.fullmatch(value):
        raise IntegrityError('invalid SHA-256 object identifier')
    return value


def metadata(value):
    integer(value['mode'], 0, 0o777, 'permission')
    integer(value['mtime_ns'], -(2**63), 2**63 - 1, 'mtime_ns')


def validate_tree(tree, maximum):
    fields(tree, ('format', 'mode', 'mtime_ns', 'entries'), 'tree')
    if type(tree['format']) is not int or tree['format'] != 1:
        raise IntegrityError('unsupported tree format')
    metadata(tree)
    if not isinstance(tree['entries'], list):
        raise IntegrityError('tree entries must be a list')
    previous = None
    for entry in tree['entries']:
        if not isinstance(entry, dict):
            raise IntegrityError('invalid tree entry')
        name = safe_name(entry.get('name'))
        if previous is not None and name <= previous:
            raise IntegrityError('tree names must be unique and sorted')
        previous = name
        kind = entry.get('type')
        if kind == 'dir':
            fields(entry, ('name', 'type', 'tree'), 'directory entry')
            valid_hash(entry['tree'])
        elif kind == 'file':
            fields(entry, ('name', 'type', 'mode', 'mtime_ns', 'size', 'sha256', 'chunks'), 'file entry')
            metadata(entry)
            integer(entry['size'], 0, 2**63 - 1, 'file size')
            valid_hash(entry['sha256'])
            if not isinstance(entry['chunks'], list):
                raise IntegrityError('file chunks must be a list')
            total = 0
            for chunk in entry['chunks']:
                fields(chunk, ('id', 'size'), 'chunk reference')
                valid_hash(chunk['id'])
                integer(chunk['size'], 1, maximum, 'chunk size')
                total += chunk['size']
            if total != entry['size']:
                raise IntegrityError('chunk lengths do not sum to file size')
        else:
            raise IntegrityError('unsupported snapshot entry type')
    return tree


def validate_snapshot(value, config):
    fields(value, ('format', 'repo_id', 'created_ns', 'label', 'source_name',
                   'tree', 'counts', 'chunker', 'compression'), 'snapshot')
    if type(value['format']) is not int or value['format'] != 1:
        raise IntegrityError('unsupported snapshot format')
    if value['repo_id'] != config['id']:
        raise IntegrityError('snapshot belongs to a different repository')
    integer(value['created_ns'], 0, 2**63 - 1, 'snapshot timestamp')
    for key in ('label', 'source_name'):
        if not isinstance(value[key], str) or len(value[key]) > 1024:
            raise IntegrityError('invalid snapshot ' + key)
    valid_hash(value['tree'])
    fields(value['counts'], ('files', 'directories', 'bytes', 'chunk_references'), 'snapshot counts')
    for key, count in value['counts'].items():
        integer(count, 0, 2**63 - 1, key)
    if value['chunker'] != config['chunker'] or value['compression'] != config['compression']:
        raise IntegrityError('snapshot/config format mismatch')
    return value


def validate_config(config):
    fields(config, ('format', 'id', 'chunker', 'compression', 'encrypted'), 'config')
    if type(config['format']) is not int or config['format'] != 1:
        raise IntegrityError('unsupported repository format')
    valid_hash(config['id'])
    if config['encrypted'] is not False or config['compression'] != 'zlib6-if-smaller':
        raise IntegrityError('unsupported compression/encryption format')
    try:
        validate_params(config['chunker'])
    except VaultError as exc:
        raise IntegrityError(str(exc)) from exc
    return config
