#!/usr/bin/env python3
"""Capture at most N pages and their exact GET URLs into a fresh directory."""
import argparse
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from turnback import OAI, identify, initial, parse_source, request_params, request_url, validate_list_envelope


def get(url, path, list_base=None):
    request = Request(url, headers={'User-Agent': 'HarvestTurnback/1.0 OAI-PMH selective acquisition'})
    try:
        response = urlopen(request, timeout=45)
    except HTTPError as exc:
        if list_base is None or exc.code not in (400, 422):
            exc.close()
            raise
        # Some repositories return a usable OAI protocol error through HTTP 4xx.
        response = exc
    with response:
        status = response.status
        data = response.read()
    root, _, _ = parse_source(data)
    if list_base is not None:
        validate_list_envelope(root, list_base, request_params(list_base, url), status)
    path.write_bytes(data)
    return status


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
            status = get(url, page, list_base=repo['baseURL'])
            window['pages'].append({'url':url, 'response':page.name, 'http_status':status})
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
