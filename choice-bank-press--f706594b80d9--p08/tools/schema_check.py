#!/usr/bin/env python3
"""Compile the official QTI 3.0.1 item schema offline; optionally fetch its pinned files."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from zipfile import ZipFile

from lxml import etree

SCHEMA = 'https://purl.imsglobal.org/spec/qti/v3p0/schema/xsd/imsqti_itemv3p0p1_v1p0.xsd'
CP = '{http://www.imsglobal.org/xsd/qti/qtiv3p0/imscp_v1p1}'
LOCK = Path(__file__).with_name('schema-lock.json')


def file_for(cache, url):
    return cache / (hashlib.sha256(url.encode()).hexdigest()[:16] + '-' + url.rsplit('/', 1)[1])


def build(cache, allow_fetch):
    cache.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text())
    files = {}

    def acquire(url):
        if url in files:
            return
        if url not in lock:
            raise ValueError('unexpected schema dependency ' + url)
        path = file_for(cache, url)
        if not path.exists():
            if not allow_fetch:
                raise ValueError('cache missing for ' + url + ' (use --fetch once)')
            with urlopen(Request(url, headers={'User-Agent': 'Choice Bank Press XSD verifier'}), timeout=45) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != lock[url]:
                raise ValueError('download hash mismatch for ' + url)
            path.write_bytes(data)
        if hashlib.sha256(path.read_bytes()).hexdigest() != lock[url]:
            raise ValueError('cache hash mismatch for ' + url)
        files[url] = path
        tree = etree.parse(str(path), etree.XMLParser(resolve_entities=False, no_network=True))
        locations = tree.xpath('/*/xs:include/@schemaLocation|/*/xs:import/@schemaLocation|/*/xs:redefine/@schemaLocation',
                               namespaces={'xs': 'http://www.w3.org/2001/XMLSchema'})
        for location in locations:
            acquire(urljoin(url, location).replace('http://', 'https://', 1))

    acquire(SCHEMA)

    class Resolver(etree.Resolver):
        def resolve(self, url, pubid, context):
            url = url.replace('http://', 'https://', 1)
            if url not in files:
                raise ValueError('schema not in cache ' + url)
            return self.resolve_string(files[url].read_bytes(), context, base_url=url)

    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    parser.resolvers.add(Resolver())
    return etree.XMLSchema(etree.fromstring(files[SCHEMA].read_bytes(), parser, base_url=SCHEMA)), files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', required=True, type=Path)
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('package', type=Path)
    args = parser.parse_args()
    schema, files = build(args.cache, args.fetch)
    print('Compiled', len(files), 'SHA-256-verified official schema documents')
    safe = etree.XMLParser(resolve_entities=False, no_network=True)
    with ZipFile(args.package) as bank:
        manifest = etree.fromstring(bank.read('imsmanifest.xml'), safe)
        items = manifest.findall(f'{CP}resources/{CP}resource[@type="imsqti_item_xmlv3p0"]')
        if not items:
            raise ValueError('manifest contains no QTI items')
        for item in items:
            path = item.attrib['href']
            data = bank.read(path)
            root = etree.fromstring(data, safe)
            schema.assertValid(root)
            print('VALID', path, hashlib.sha256(data).hexdigest())
        # Verify the active validator actually rejects a nonconforming document.
        del root.attrib['identifier']
        if schema.validate(root):
            raise ValueError('validator accepted an item without its required identifier')
        print('REJECTED negative control (missing required item identifier)')


if __name__ == '__main__':
    main()
