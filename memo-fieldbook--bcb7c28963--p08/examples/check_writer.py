"""Create DB3 files with dbf and compare a Fieldbook export with dbfread."""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from dbfread import DBF

APP = Path(__file__).resolve().parents[1] / 'fieldbook.py'
FIRST = 'Café ridge.\r\n' + 'Gravel over clay. ' * 65
STRADDLES = 'é' * 511
DELETED = 'Historical well.\r\n' * 30
REVISED = 'Clay with peat; revised measurement.'


def generate(root):
    import dbf
    root.mkdir()
    writer = dbf.Table(str(root/'transects.dbf'), 'SITE C(16); OBS M; ANNOT M',
                       dbf_type='db3', codepage='cp850')
    writer.open(dbf.READ_WRITE)
    try:
        writer.append(('Rivière', FIRST, STRADDLES))
        writer.append(('Well', DELETED, 'Short note.'))
        writer.append({'SITE': 'Pending'})
        writer.append({'SITE': 'Delta', 'OBS': 'Obsolete measurement.'})
        with writer[3] as row:
            row.OBS = REVISED
        dbf.delete(writer[1])
    finally:
        writer.close()


def check(root):
    dbf_path = root/'transects.dbf'
    dbt = (root/'transects.dbt').read_bytes()
    reader = DBF(str(dbf_path), encoding='cp850')
    # Its public API separates active and deleted rows; SITE is unique in this fixture.
    active = list(reader)
    deleted = list(reader.deleted)
    oracle = {r['SITE']: (r, 'active') for r in active}
    oracle.update({r['SITE']: (r, 'deleted') for r in deleted})
    assert len(active) == 3 and [r['SITE'] for r in deleted] == ['Well']
    assert oracle['Rivière'][0]['OBS'] == FIRST
    assert oracle['Rivière'][0]['ANNOT'] == STRADDLES
    assert oracle['Well'][0]['OBS'] == DELETED
    assert oracle['Delta'][0]['OBS'] == REVISED
    assert b'Obsolete measurement.' in dbt
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/'export'
        summary = json.loads(subprocess.check_output([sys.executable, APP, 'export', dbf_path,
                                                      dest, '--encoding', 'cp850']))
        assert (dest/'source.dbt').read_bytes() == dbt
        assert (dest/'source.dbf').read_bytes() == dbf_path.read_bytes()
        verify = json.loads(subprocess.check_output([sys.executable, APP, 'verify', dest]))
        manifest = json.loads((dest/'manifest.json').read_text())
        rows = [json.loads(s) for s in (dest/'rows.jsonl').read_text().splitlines()]
        memos = {r['block']: r for r in map(json.loads, (dest/'memos.jsonl').read_text().splitlines())}
        assert [r['fields'][0]['text'] for r in rows] == ['Rivière', 'Well', 'Pending', 'Delta']
        results = []
        for row in rows:
            site = row['fields'][0]['text']
            other, state = oracle[site]
            assert row['state'] == state
            for i, name in enumerate(('OBS', 'ANNOT'), 1):
                ref = row['fields'][i]
                if ref['status'] == 'blank':
                    assert other[name] is None
                    continue
                memo = memos[ref['block']]
                raw = dbt[memo['start']:memo['end']]
                assert memo['reading']['text'] == raw.decode('cp850') == other[name]
                assert memo['sha256'] == hashlib.sha256(raw).hexdigest()
                assert dbt[memo['end']:memo['terminator_end']] == b'\x1a\x1a'
                results.append({'row': row['row'], 'field': name, 'block': ref['block'],
                                'payload_bytes': len(raw), 'pair_at': memo['end']})
        assert len(results) == len(memos) == 5
        assert any(x['payload_bytes'] > 1024 for x in results)
        assert any(x['pair_at'] % 512 == 511 for x in results)
        assert b'Obsolete measurement.' not in (dest/'memos.jsonl').read_bytes()
        assert summary['issues'] == {}, summary['issues']
        layout = manifest['dbt_layout']
        assert layout['tail'] == 'ends_at_memo_terminator'
        return {'writer': 'dbf 0.99.11 / db3', 'reader': f'dbfread {version("dbfread")}',
                'summary': summary, 'independent_comparison': results,
                'unreferenced_old_revision_found_only_in_source': True, 'dbt_layout': layout,
                'sha256_verified_members': verify['verified_sha256_members']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('write-and-check', 'check'))
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    if args.mode == 'write-and-check':
        if version('dbf') != '0.99.11':
            parser.error('use dbf==0.99.11 to reproduce the writer')
        generate(args.directory)
    print(json.dumps(check(args.directory), indent=2))
