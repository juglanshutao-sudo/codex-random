"""Compare CLI exports with the specifically scoped IRT assertions in examples/irt."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / 'examples' / 'irt'


def compare(program, path):
    run = subprocess.run([sys.executable, '-B', program, '--format', 'json', path],
                         check=False, capture_output=True)
    output = json.loads(run.stdout)
    tree = ET.parse(path.with_suffix('.sch'))
    text = output['cues'][1]['text']
    raw = path.read_bytes()
    private_ok = None
    if '0166' in path.name:
        expected = tree.find(".//{*}let[@name='expected_value']").get('value')[1:-1]
        if path.name.endswith('001.stl'):
            expected = '\N{NO-BREAK SPACE}' + expected
    else:
        assertions = [e.get('test').split("'")[1] for e in tree.findall('.//{*}assert')
                      if e.get('test').startswith("normalize-space(.) = '")]
        expected = next(a for a in assertions if a.startswith('Block_'))
        text = ' '.join(text.split())
        if 'fe' in assertions:
            block = next(b for b in output['blocks'] if b['role'] == 'private')
            start, stop = block['payload_range']
            private_ok = base64.b64encode(raw[start:stop]).decode() in assertions
    codes = [d['code'] for d in output['diagnostics']]
    reserved = path.name == 'requirement-0208-003.stl'
    return {'case': path.stem, 'sha256': hashlib.sha256(raw).hexdigest(),
            'expected': expected, 'observed': text, 'private_payload_matches': private_ok,
            'diagnostics': codes, 'exit': run.returncode,
            'pass': (text == expected and private_ok is not False
                     and codes == (['reserved_extension'] if reserved else [])
                     and run.returncode == (2 if reserved else 0))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--program', type=Path, default=ROOT / 'spool.py')
    args = parser.parse_args()
    results = [compare(args.program, f) for f in sorted(CORPUS.glob('*.stl'))]
    assert len(results) == 9
    print(json.dumps(results, ensure_ascii=False, indent=2))
    sys.exit(0 if all(row['pass'] for row in results) else 1)
