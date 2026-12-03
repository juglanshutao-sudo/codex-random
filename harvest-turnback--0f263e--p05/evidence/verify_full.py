"""Verify private raw full captures, output only derived counts, dates and digests."""
import argparse
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from turnback import OAI, audit, request_url

def summarize(identify, paths, clock):
    base = ET.parse(identify).findtext('.//'+OAI+'baseURL')
    params = {'verb':'ListRecords', 'metadataPrefix':'oai_dc'}
    pages = []
    for path in paths:
        pages.append({'url':request_url(base, params),'response':str(path.resolve())})
        token = ET.parse(path).find(OAI+'ListRecords/'+OAI+'resumptionToken')
        if token is not None and token.text:
            params = {'verb':'ListRecords', 'resumptionToken':token.text}
    with TemporaryDirectory() as tmp:
        manifest = Path(tmp)/'journal.json'
        manifest.write_text(json.dumps({'identify':str(identify.resolve()),'scope':{'metadataPrefix':'oai_dc'},
                                        'windows':[{'pages':pages}]}))
        out = audit(manifest, clock)
    result = out['windows'][0]
    return {'as_of':clock,'identify_sha256':sha256(identify.read_bytes()).hexdigest(),
            'pages':result['pages'],'unique_versions':len(out['changes']),
            'same_stamp_conflicts':len(out['conflicts']), 'state':result['state'],
            'checkpoint':out['checkpoint'],'next_keys':sorted(params), 'command_next_sha256':
            sha256((out['next_request'] or '').encode()).hexdigest()}

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('identify', type=Path)
    parser.add_argument('pages', nargs='+', type=Path)
    parser.add_argument('--as-of', required=True)
    args=parser.parse_args()
    print(json.dumps(summarize(args.identify,args.pages,args.as_of), indent=2))
