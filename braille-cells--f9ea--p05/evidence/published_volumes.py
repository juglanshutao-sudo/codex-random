"""Exercise the shipping CLI on BANA's two published IPA BRF volumes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from v0_probe import VOLUMES, fetch

CLI = [sys.executable, str(Path(__file__).resolve().parents[1] / 'braille_cells.py')]


def run(lookups=False):
    reports = []
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory) / 'volume.brf'
        proof = Path(directory) / 'proof.txt'
        restored = Path(directory) / 'restored.brf'
        for url, digest, expected in VOLUMES:
            source.write_bytes(fetch(url, digest))
            args = ['--json', '--width', str(expected[1]), '--height', str(expected[2])]
            report = json.loads(subprocess.check_output([*CLI, 'check', source, *args]))
            subprocess.run([*CLI, 'decode', source, '-o', proof], check=True)
            unicode_report = json.loads(subprocess.check_output([*CLI, 'check', '--from', 'unicode', proof, *args]))
            subprocess.run([*CLI, 'encode', proof, '-o', restored], check=True)
            geometry = report['pages'], report['max_width'], report['max_height']
            if geometry != expected or restored.read_bytes() != source.read_bytes():
                raise ValueError('Publication measurement or saved-file round trip failed')
            if dict(unicode_report, format='brf') != report:
                raise ValueError('BRF and Unicode proofs have different physical reports')
            if lookups:
                position = ['--page', str(expected[0]), '--line', str(expected[2]),
                            '--cell', str(expected[1]), '--json']
                reading = json.loads(subprocess.check_output([*CLI, 'inspect', source, *position]))
                paired = json.loads(subprocess.check_output([*CLI, 'inspect', proof, '--from', 'unicode', *position]))
                source_row = source.read_bytes().split(b'\f')[expected[0]-1].splitlines()[expected[2]-1]
                if reading != paired or reading['brf'] != chr(source_row[expected[1]-1]):
                    raise ValueError('Corner lookup disagrees with source bytes or saved proof')
                reports.append({'source_sha256': digest, 'reading': reading, 'encodings_agree': True})
                continue
            reports.append({'source': url, 'brf_sha256': digest, 'report': report,
                            'saved_proof_sha256': hashlib.sha256(proof.read_bytes()).hexdigest(),
                            'saved_roundtrip_identical': True, 'proof_geometry_identical': True})
    return reports


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lookups', action='store_true', help='report a corner-cell inspection from each volume')
    print(json.dumps(run(parser.parse_args().lookups), indent=2))
