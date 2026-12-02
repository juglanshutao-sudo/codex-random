"""Real subprocess exits at persistence boundaries plus on-disk bit corruption."""
import argparse
import os
from pathlib import Path
import tempfile

from common import cli, fixture, sha, work_parent, write_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', default='evidence/failure-probes.json')
    args = parser.parse_args()
    points = ['chunk_temp_fsync', 'chunk_published', 'tree_temp_fsync',
              'tree_published', 'snapshot_temp_fsync', 'snapshot_published']
    report = {'probe': 'actual os._exit(86), not power-loss emulation', 'publication': []}
    with tempfile.TemporaryDirectory(dir=work_parent()) as temp:
        work = Path(temp)
        for point in points:
            area = work / point
            area.mkdir()
            source, repo = area / 'source', area / 'repo'
            source.mkdir()
            old_data, new_data = fixture('old', 150000), fixture(point, 170000)
            (source / 'payload.bin').write_bytes(old_data)
            cli('init', repo)
            old, _ = cli('snapshot', repo, source, '--label', 'old')
            (source / 'payload.bin').write_bytes(new_data)
            _, killed = cli('snapshot', repo, source, '--label', 'interrupted',
                            env=dict(os.environ, BOUNDARY_VAULT_FAULT=point), expected=86)
            listing, _ = cli('list', repo)
            check, _ = cli('verify', repo, '--all')
            cli('restore', repo, old['snapshot'], '--into', area / 'old-restore')
            restored_old = (area / 'old-restore/payload.bin').read_bytes()
            assert restored_old == old_data
            new_ids = [s['snapshot'] for s in listing['snapshots'] if s['snapshot'] != old['snapshot']]
            assert len(new_ids) == (1 if point == 'snapshot_published' else 0)
            new_restored = None
            if new_ids:
                cli('restore', repo, new_ids[0], '--into', area / 'new-restore')
                new_restored = (area / 'new-restore/payload.bin').read_bytes()
                assert new_restored == new_data
            report['publication'].append({'point': point, 'exit': killed.returncode,
                'stderr': killed.stderr.strip(), 'published_snapshots': len(listing['snapshots']),
                'old_restore_matches': True, 'old_restore_sha256': sha(restored_old),
                'new_visible': bool(new_ids), 'new_restore_matches': True if new_restored is not None else None,
                'new_restore_sha256': sha(new_restored) if new_restored is not None else None,
                'verify': check, 'temporary_files_remaining': len(list(repo.rglob('.tmp-*')))})
        area = work / 'corruption'
        area.mkdir()
        source, repo = area / 'source', area / 'repo'
        source.mkdir()
        data = fixture('damage-me', 150000)
        (source / 'payload.bin').write_bytes(data)
        cli('init', repo)
        snap, _ = cli('snapshot', repo, source)
        info, _ = cli('inspect', repo, snap['snapshot'], '--path', 'payload.bin')
        chunk = info['entries']['payload.bin']['chunks'][0]['id']
        object_path = repo / 'objects' / chunk[:2] / chunk
        original = object_path.read_bytes()
        damaged = bytearray(original)
        damaged[-1] ^= 128
        object_path.chmod(0o600)
        object_path.write_bytes(damaged)
        check, _ = cli('verify', repo, '--all', expected=3)
        _, failure = cli('restore', repo, snap['snapshot'], '--into', area / 'target', expected=3)
        assert not (area / 'target').exists()
        assert not list(area.glob('.bv-restore-*'))
        report['corruption'] = {'chunk': chunk, 'byte_offset_in_object': len(damaged) - 1,
            'stored_sha256_before': sha(original), 'stored_sha256_after': sha(damaged),
            'verify': check, 'restore_exit': failure.returncode,
            'restore_stderr': failure.stderr.strip(), 'target_absent': True, 'staging_cleaned': True}
    write_json(args.out, report)
    print(f'Saved {args.out}: six process-crash boundaries and one real disk-corruption probe passed.')


if __name__ == '__main__':
    main()
