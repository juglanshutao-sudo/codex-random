"""Offline independent XPath/count oracle for the end-to-end CLI.

Requires optional lxml. The actual application and its unit tests only need Python.
"""
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]


def verify(path, source=None):
    xml = source if source is not None else path.read_bytes()
    args = [sys.executable, str(ROOT/'jats_thread.py'), '-', '--links', '--format', 'json']
    p = subprocess.run(args, input=xml, capture_output=True)
    if p.returncode not in (0, 1):
        raise ValueError(p.stderr.decode())
    result = json.loads(p.stdout)
    tree = etree.fromstring(xml, etree.XMLParser(load_dtd=False, no_network=True, resolve_entities=False, collect_ids=False))
    uri = etree.QName(tree).namespace
    xref_tag = '{' + uri + '}xref' if uri else 'xref'
    ids = {}
    for node in tree.iter():
        for name in ('id', '{http://www.w3.org/XML/1998/namespace}id'):
            if name in node.attrib:
                key = node.get(name).strip(' \t\r\n')
                if node not in ids.setdefault(key, []):
                    ids[key].append(node)
    xrefs = list(tree.iter(xref_tag))
    expected = [(node, token) for node in xrefs for token in node.get('rid', '').split()]
    assert len(expected) == len(result['links'])
    for (node, token), link in zip(expected, result['links']):
        namespaces = result['namespaces']
        assert link['rid'] == token
        assert tree.xpath(link['source']['path'], namespaces=namespaces) == [node]
        resolved = [tree.xpath(t['path'], namespaces=namespaces)[0] for t in link['targets']]
        assert resolved == ids.get(token, [])
    for finding in result['findings']:
        for loc in [finding['location'], *finding['related']]:
            nodes = tree.xpath(loc['path'], namespaces=result['namespaces'])
            assert len(nodes) == 1
            assert etree.QName(nodes[0]).localname == loc['name']
    return result['summary']


if __name__ == '__main__':
    for name in ('elife-00799-v2.xml', 'galley.xml'):
        file = ROOT/'examples'/name
        print(name, verify(file))
    # The same real editorial, reminted into a namespace so both cases have a durable fixture.
    published = ROOT/'examples/elife-00799-v2.xml'
    original = published.read_bytes()
    ns = original.replace(b'<article article-type=', b'<article xmlns="urn:editorial:archive" article-type=', 1)
    print('publisher namespace variant', verify(published, ns))
    # Twenty deterministic copyediting mutations change exactly one published target token.
    for i in range(20):
        root = etree.fromstring(ns, etree.XMLParser(no_network=True))
        callouts = list(root.iter('{urn:editorial:archive}xref'))
        selected = Random(i).choice(callouts)
        selected.set('rid', selected.get('rid') + ' missing-' + str(i))
        s = verify(published, etree.tostring(root))
        assert s['edge_status'] == {'matched': 4, 'missing-target': 1} and s['errors'] == 1
    print('20 publisher-XML mutations verified, including each source and target XPath')
