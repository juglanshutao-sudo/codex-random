"""Repeat the recorded official-corpus run. Use --dir to read downloaded files offline."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kin import audit

parser = ArgumentParser(description=__doc__)
parser.add_argument('--dir', type=Path)
args = parser.parse_args()
for name, expected in json.loads((ROOT/'evidence/official.json').read_text()).items():
    if args.dir:
        data = (args.dir/name).read_bytes()
    else:
        with urlopen('https://gedcom.io/testfiles/gedcom70/'+name,timeout=15) as res:
            data = res.read()
    if sha256(data).hexdigest() != expected['sha256']:
        raise SystemExit(name+' changed upstream; compare the file before updating the recorded digest.')
    summary = audit(data)['summary']
    assert summary == expected['summary'], (name, summary)
    print(name, summary)
