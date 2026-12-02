"""Independent canonical fixtures for complete relative-path byte boundaries.

No production validator or serializer is imported. These fixtures deliberately
exercise metadata paths longer than an ordinary one-shot filesystem pathname.
"""
import hashlib
import json
from pathlib import Path


def canonical_fixture(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       separators=(',', ':')) + '\n').encode('utf-8')


def forge_path(repo, length, kind, multibyte=False):
    repo = Path(repo)
    if length not in (4096, 4097) or kind not in ('file', 'dir'):
        raise ValueError('fixture accepts 4096/4097 bytes and file/dir')
    widths = [255] * 16 + [1]
    if length == 4096:
        widths[0] -= 1
    def component(width):
        return ('界' * (width // 3) + 'd' * (width % 3)) if multibyte else 'd' * width
    parts = [component(width) for width in widths]
    relative = '/'.join(parts)
    assert len(relative.encode('utf-8')) == length
    config = json.loads((repo / 'config.json').read_text())
    def put(directory, value):
        raw = canonical_fixture(value)
        identifier = hashlib.sha256(raw).hexdigest()
        (repo / directory / (identifier + '.json')).write_bytes(raw)
        return identifier
    entries = []
    if kind == 'file':
        entries = [{'name': parts[-1], 'type': 'file', 'mode': 0o600,
                    'mtime_ns': 0, 'size': 0, 'sha256': hashlib.sha256(b'').hexdigest(), 'chunks': []}]
    tree = put('trees', {'format': 1, 'mode': 0o700, 'mtime_ns': 0, 'entries': entries})
    directory_parts = parts[:-1] if kind == 'file' else parts
    for name in reversed(directory_parts):
        tree = put('trees', {'format': 1, 'mode': 0o700, 'mtime_ns': 0,
                             'entries': [{'name': name, 'type': 'dir', 'tree': tree}]})
    sid = put('snapshots', {'format': 1, 'repo_id': config['id'], 'created_ns': 1,
        'label': f'path-{length}-{kind}-utf8-{multibyte}', 'source_name': 'independent-path-fixture',
        'tree': tree, 'counts': {'files': int(kind == 'file'), 'directories': len(directory_parts) + 1,
                               'bytes': 0, 'chunk_references': 0},
        'chunker': config['chunker'], 'compression': config['compression']})
    return sid, parts
