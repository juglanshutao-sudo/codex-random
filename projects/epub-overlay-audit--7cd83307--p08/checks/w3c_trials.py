"""Audit W3C mol-navigation, then change one timing or resource at a time."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SMIL = '{http://www.w3.org/ns/SMIL}'


def summarize(report):
    last = report['chapters'][-1]['passages'][-1]
    return dict(known_seconds=report['known_clip_sum_s'], duration_s=report['duration_s'],
                recorded_runs=sum(c['coverage']['recorded'] for c in report['chapters']),
                last_end_s=last.get('end_s'), last_end_source=last.get('end_source'),
                diagnoses=[d['code'] for d in report['diagnostics']],
                measured=report.get('audio_measurements', {}))


def read_source(path):
    if path.is_dir():
        return {p.relative_to(path).as_posix(): p.read_bytes() for p in sorted(path.rglob('*')) if p.is_file()}
    with ZipFile(path) as book:
        return {p: book.read(p) for p in book.namelist() if not p.endswith('/')}


def compare(source, folder):
    files = read_source(source)
    digest = hashlib.sha256()
    for name, data in sorted(files.items()):
        digest.update(name.encode() + b'\x00' + hashlib.sha256(data).digest())
    content_hash = digest.hexdigest()
    if content_hash != 'ba2e8b0ea2b999fc2504b1e06f08d2661618d6dd2db81462105b7b324b4d217c':
        raise ValueError(f'This experiment requires the pinned mol-navigation member set, got {content_hash}')
    output = dict(upstream='w3c/epub-tests@37a569fc3748cb42d6b0013ff113385422267699:tests/mol-navigation',
                  members_sha256=content_hash, trials={})
    for case in ['original', 'omitted-final-end', 'clip-past-audio', 'misdeclared-bytes']:
        trial = files.copy()
        if case == 'misdeclared-bytes':
            trial['EPUB/audio/ch2.mp3'] = b'Example text posing as an MP3.'
        if case in {'omitted-final-end', 'clip-past-audio'}:
            timing = 'EPUB/mo/ch2.smil'
            root = ET.fromstring(trial[timing])
            last = root.findall('.//' + SMIL + 'audio')[-1]
            if case == 'omitted-final-end':
                del last.attrib['clipEnd']
            else:
                last.set('clipEnd', '9s')
            trial[timing] = ET.tostring(root)
        path = folder/(case + '.epub')
        with ZipFile(path, 'w') as z:
            for name in ['mimetype'] + sorted(set(trial) - {'mimetype'}):
                z.writestr(name, trial[name])
        results = {}
        for mode in ['metadata', 'probe']:
            command = [sys.executable, '-B', str(ROOT/'atlas.py'), str(path)]
            if mode == 'probe':
                command.append('--probe-audio')
            proc = subprocess.run(command, capture_output=True, text=True)
            if proc.returncode != 1:  # The control itself has two editorial warnings.
                raise RuntimeError(proc.stderr)
            results[mode] = summarize(json.loads(proc.stdout))
        output['trials'][case] = results
    trials = output['trials']
    assert trials['original']['probe']['diagnoses'] == ['repeated-text', 'unmapped-text']
    assert trials['original']['probe']['duration_s'] == '36.266'
    assert trials['omitted-final-end']['metadata']['duration_s'] is None
    assert trials['omitted-final-end']['probe']['last_end_source'] == 'measured'
    assert trials['clip-past-audio']['probe']['diagnoses'].count('invalid-audio') == 1
    assert trials['misdeclared-bytes']['probe']['diagnoses'].count('invalid-audio') == 2
    return output


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source', type=Path, help='pinned tests/mol-navigation directory or packed EPUB')
    options = cli.parse_args()
    with TemporaryDirectory() as temp:
        print(json.dumps(compare(options.source, Path(temp)), indent=2))
