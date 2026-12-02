"""Replay eight published GO cases with the bundled projection or the official full archive."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FULL_HASH = '385331279bd6d44666a6959a9a1719d9b3600c7801313d33745f043934d1912f'


def read_table(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle, delimiter='\t'))


def replay(archive):
    if archive is not None:
        checksum = hashlib.sha256()
        with archive.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b''):
                checksum.update(chunk)
        if checksum.hexdigest() != FULL_HASH:
            raise ValueError('archive SHA-256 differs from the pinned 2024-11-03 release')
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp) / 'result'
        subprocess.run([sys.executable, '-B', str(ROOT / 'term_ferry.py'), 'migrate',
                        str(archive or HERE / 'go-subset.obo'), str(HERE / 'cases.tsv'),
                        '--out', str(folder)], check=True)
        got = read_table(folder / 'mapping.tsv')
        expected = read_table(HERE / 'expected.tsv')
        observed = [{'case': json.loads(row['context_json'])['case'], **{k: row[k] for k in
                     ('status', 'output_id', 'reasons', 'consider')}} for row in got]
        if observed != expected:
            raise ValueError(f'published cases differ: {observed}')
        labels = [item['name'] for item in json.loads(got[-1]['candidate_details_json'])]
        if labels != ['DNA replication', 'chromosome segregation', 'chromosome organization']:
            raise ValueError(f'curator suggestions differ: {labels}')
        report = json.loads((folder / 'manifest.json').read_text())
        if archive and report['ontology']['sha256'] != FULL_HASH:
            raise ValueError('manifest does not describe pinned release')
        print(f"{report['records']} archive cases matched; {len(labels)} named suggestions; "
              f"OBO data-version {report['ontology']['data-version']}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', nargs='?', type=Path,
                        help='optional path to the exact uncompressed 2024-11-03 go-basic.obo')
    try:
        replay(parser.parse_args().archive)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f'replay: {exc}\n')
