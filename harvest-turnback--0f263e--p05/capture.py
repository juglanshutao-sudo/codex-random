#!/usr/bin/env python3
"""Capture at most N pages and their exact GET URLs into a fresh directory."""
import argparse
import json
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from turnback import OAI, identify, initial, request_url


def get(url, path):
    request = Request(url, headers={'User-Agent': 'HarvestTurnback/1.0 OAI-PMH selective acquisition'})
    with urlopen(request, timeout=45) as response:
        data = response.read()
    path.write_bytes(data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('endpoint')
    p.add_argument('directory', type=Path)
    p.add_argument('--prefix', default='oai_dc')
    p.add_argument('--set', dest='set_spec')
    p.add_argument('--from', dest='start')
    p.add_argument('--until')
    p.add_argument('--pages', type=int, default=1)
    args = p.parse_args()
    if args.pages < 1 or bool(args.start) != bool(args.until):
        p.error('supply a positive page cap and both bounds, or neither bound')
    try:
        args.directory.mkdir(parents=True, exist_ok=False)
        base = args.endpoint
        ipath = args.directory / 'identify.xml'
        get(request_url(base, {'verb':'Identify'}), ipath)
        repo = identify(ipath)
        scope = {'metadataPrefix': args.prefix}
        if args.set_spec:
            scope['set'] = args.set_spec
        window = {'pages': []}
        if args.start:
            window.update({'from':args.start, 'until':args.until})
        params = initial(scope, window, repo['granularity'])
        manifest = {'identify':'identify.xml', 'scope':scope, 'windows':[window]}
        journal = args.directory / 'journal.json'
        def save():
            tmp = journal.with_suffix('.tmp')
            tmp.write_text(json.dumps(manifest, indent=2) + '\n')
            tmp.replace(journal)
        save()
        for n in range(1, args.pages + 1):
            url = request_url(repo['baseURL'], params)
            page = args.directory / f'page-{n}.xml'
            get(url, page)
            window['pages'].append({'url':url, 'response':page.name})
            save()
            root = ET.parse(page).getroot()
            token = root.find(OAI+'ListRecords/'+OAI+'resumptionToken')
            if token is None or not token.text:
                break
            params = {'verb':'ListRecords', 'resumptionToken':token.text}
        print(journal)
    except (OSError, URLError, ET.ParseError, ValueError) as exc:
        p.exit(2, f'capture stopped: {exc}\n')


if __name__ == '__main__':
    main()
