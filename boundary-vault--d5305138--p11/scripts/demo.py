"""Frozen same-history comparison; every snapshot uses a fresh CLI process."""
import argparse
import binascii
import csv
import io
import json
import os
from pathlib import Path
import platform
import struct
import tempfile
import zipfile
import zlib

from common import ROOT, cli, fixture, sha, work_parent, write_json


def png(pixels, width, height):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', binascii.crc32(kind + data) & 0xffffffff)
    rows = b''.join(b'\0' + pixels[i * width * 3:(i + 1) * width * 3] for i in range(height))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b''))


def zipped(payload):
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as bundle:
        for name, data in [('readme.txt', b'Original deterministic Boundary Vault demo bundle.\n'),
                           ('payload.bin', payload)]:
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
    return out.getvalue()


def histories(protocol):
    cases = {c['name']: c for c in protocol['cases']}
    raw = fixture('raw', cases['raw']['bytes'])
    yield 'raw', 'payload.raw', [raw, fixture('prefix', 137) + raw, raw[401:]]
    count = cases['csv']['rows']
    header = b'sequence,temperature_c,voltage_v,note\n'
    def row(i):
        return f'{i},{20 + ((i * 7919) % 5000) / 1000:.3f},{3 + ((i * 104729) % 10000) / 10000:.4f},sample-{i % 97}\n'.encode()
    body = b''.join(row(i) for i in range(count))
    csv_data = header + body
    yield 'csv', 'measurements.csv', [csv_data, header + b'-1,20.000,3.0000,inserted\n' + body,
                                    csv_data + b''.join(row(i) for i in range(count, count + 400))]
    width, height = cases['png']['width'], cases['png']['height']
    pixels = fixture('pixels', width * height * 3)
    local = bytearray(pixels)
    for y in range(80, 112):
        for x in range(64, 96):
            local[(y * width + x) * 3:(y * width + x) * 3 + 3] = b'\xe1\x95\x4a'
    global_change = bytes((v + 3) % 256 for v in pixels)
    yield 'png', 'image.png', [png(p, width, height) for p in (pixels, local, global_change)]
    payload = fixture('zip-payload', cases['zip']['bytes'])
    yield 'zip', 'bundle.zip', [zipped(payload), zipped(fixture('prefix', 137) + payload),
                               zipped(fixture('zip-rewrite', len(payload)))]


def disk_accounting(repo):
    files = [p.stat() for p in repo.rglob('*') if p.is_file()]
    return sum(s.st_size for s in files), sum(s.st_blocks * 512 for s in files)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='evidence/demo')
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    protocol_path = ROOT / 'examples/protocol.json'
    protocol = json.loads(protocol_path.read_text())
    records, evidence, boundary_records = [], [], []
    with tempfile.TemporaryDirectory(dir=work_parent()) as temp:
        work = Path(temp)
        for case, filename, versions in histories(protocol):
            for mode in protocol['modes']:
                area = work / (case + '-' + mode)
                area.mkdir()
                source, repo = area / 'source', area / 'repo'
                source.mkdir()
                cli('init', repo, '--mode', mode)
                ids = []
                for version, data in enumerate(versions):
                    (source / filename).write_bytes(data)
                    os.chmod(source / filename, 0o640)
                    os.utime(source / filename, ns=(1700000000000000000, 1700000000000000000 + version))
                    os.utime(source, ns=(1700000000000000000, 1700000000000000000))
                    before, allocated_before = disk_accounting(repo)
                    snap, _ = cli('snapshot', repo, source, '--label', f'v{version}')
                    after, allocated_after = disk_accounting(repo)
                    ids.append(snap['snapshot'])
                    assert after - before == snap['new_object_bytes'] + snap['new_tree_bytes'] + snap['new_snapshot_bytes']
                    target = area / ('restored-' + str(version))
                    restored, _ = cli('restore', repo, snap['snapshot'], '--into', target)
                    restored_data = (target / filename).read_bytes()
                    assert restored_data == data
                    row = {'case': case, 'mode': mode, 'version': version,
                           'input_sha256': sha(data), **snap,
                           'new_repository_file_bytes': after - before,
                           'new_allocated_file_bytes': allocated_after - allocated_before,
                           'object_header_bytes': 13 * snap['new_objects'],
                           'compressed_payload_bytes': snap['new_object_bytes'] - 13 * snap['new_objects'],
                           'restore_matches': True}
                    records.append(row)
                    if case == 'raw' and version < 2:
                        info, _ = cli('inspect', repo, snap['snapshot'], '--path', filename)
                        boundary_records.append({'mode': mode, 'version': version, 'bytes': len(data),
                                                 'chunks': info['entries'][filename]['chunks']})
                check, _ = cli('verify', repo, '--all')
                listing, _ = cli('list', repo)
                delta, _ = cli('diff', repo, ids[0], ids[1])
                assert check['ok'] and len(listing['snapshots']) == len(versions)
                evidence.append({'case': case, 'mode': mode, 'verify': check, 'diff_v0_v1': delta,
                                 'reopened_snapshots': len(listing['snapshots'])})
    summary = []
    for case in [c['name'] for c in protocol['cases']]:
        for mode in protocol['modes']:
            rows = [r for r in records if r['case'] == case and r['mode'] == mode]
            input_bytes = sum(r['bytes'] for r in rows)
            raw_unique = sum(r['new_raw_bytes'] for r in rows)
            summary.append({'case': case, 'mode': mode, 'input_history_bytes': input_bytes,
                'unique_raw_bytes': raw_unique, 'deduplicated_fraction': 1 - raw_unique / input_bytes,
                'object_file_bytes': sum(r['new_object_bytes'] for r in rows),
                'metadata_bytes': sum(r['new_tree_bytes'] + r['new_snapshot_bytes'] for r in rows),
                'repository_file_growth': sum(r['new_repository_file_bytes'] for r in rows),
                'allocated_file_growth': sum(r['new_allocated_file_bytes'] for r in rows),
                'chunk_references': sum(r['chunk_references'] for r in rows),
                'mean_chunk_bytes': input_bytes / sum(r['chunk_references'] for r in rows),
                'cpu_seconds': sum(r['cpu_seconds'] for r in rows),
                'elapsed_seconds': sum(r['elapsed_seconds'] for r in rows),
                'compression_cpu_seconds': sum(r['compression_cpu_seconds'] for r in rows),
                'restored_versions': len(rows)})
    write_json(out / 'results.json', {'protocol_sha256': sha(protocol_path.read_bytes()),
        'environment': {'python': platform.python_version(), 'system': platform.system(),
                        'machine': platform.machine(), 'zlib': zlib.ZLIB_VERSION},
        'records': records, 'summary': summary, 'reopening_and_diff': evidence,
        'notes': ['One run per cell; timings include local filesystem costs.',
                  'Allocated bytes use st_blocks*512 for files; directory/journal overhead is excluded.',
                  'Original deterministic fixtures; no general real-world performance claim.']})
    write_json(out / 'boundaries.json', boundary_records)
    with (out / 'summary.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f'Saved {out}: {len(records)} versions restored byte-identically across four formats and three chunkers.')


if __name__ == '__main__':
    main()
