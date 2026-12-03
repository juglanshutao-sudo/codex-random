"""Optional online sample refresh. Writes the six public factual projections to a new directory."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

SAMPLE = {
    'retraction-notice': '10.1177/17588359231172420',
    'retraction-original': '10.1177/1758835920922055',
    'correction-notice': '10.1088/1361-6595/ab245f',
    'concern-notice': '10.1016/j.lungcan.2026.109332',
    'concern-original': '10.1016/j.lungcan.2003.10.006',
    'standard': '10.3789/niso-rp-45-2024',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_directory', type=Path)
    dest = parser.parse_args().new_directory
    dest.mkdir(exist_ok=False)
    for name, doi in SAMPLE.items():
        url = 'https://api.crossref.org/works/' + doi
        request = Request(url, headers={'User-Agent': 'NoticeTrails-sample/1.0'})
        with urlopen(request, timeout=20) as response:
            raw = response.read()
        payload = json.loads(raw)
        message = payload['message']
        assert message['DOI'].lower() == doi.lower()
        payload['message'] = {k: message[k] for k in
                              ('DOI', 'type', 'indexed', 'update-to', 'updated-by') if k in message}
        output = dest / (name + '.json')
        output.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8')
        print(name, url, hashlib.sha256(raw).hexdigest(), hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
