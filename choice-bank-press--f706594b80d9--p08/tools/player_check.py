#!/usr/bin/env python3
"""Click reference responses in Chromium using a pinned third-party QTI item player."""
import argparse
import base64
import csv
from decimal import Decimal, InvalidOperation
import hashlib
import html
from importlib.metadata import version
import io
import json
from pathlib import Path
import tarfile
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

PLAYER = '@citolab/qti-components'
VERSION = '9.6.2'
DIST = 'https://registry.npmjs.org/@citolab/qti-components/-/qti-components-9.6.2.tgz'
SRI = 'p+1GMUs8ItVrvA5mkCCkH7KEQQFTIRqHSimcnGC214jTkKDSLfLjL6pICop+e8i3z69CIq9T27pQ6GN5c3iM5A=='
JS_SHA256 = 'bb8f4553795c5b6ebe1f03db1429b68122be3c5f93395c2065057fa6e6943389'
CP = '{http://www.imsglobal.org/xsd/qti/qtiv3p0/imscp_v1p1}'
Q = '{http://www.imsglobal.org/xsd/imsqtiasi_v3p0}'
ORIGIN = 'http://player.test'
# At most 12 unit-sized terms are added. This margin covers binary64
# accumulation, yet is 10,000 times smaller than a 0.0000001% GIFT increment.
SCORE_TOLERANCE = Decimal('1e-13')


def compare_score(expected, observed):
    try:
        reference, actual = Decimal(expected), Decimal(str(observed))
    except (InvalidOperation, TypeError):
        return None, False
    if not reference.is_finite() or not actual.is_finite():
        return None, False
    error = abs(actual - reference)
    return error, error <= SCORE_TOLERANCE


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_player(cache, fetch):
    path = cache / 'cdn/index.js'
    if not path.exists():
        if not fetch:
            raise ValueError(f'player missing at {path}; first run with --fetch')
        with urlopen(DIST, timeout=60) as response:
            archive = response.read()
        if base64.b64encode(hashlib.sha512(archive).digest()).decode() != SRI:
            raise ValueError('npm distribution integrity mismatch')
        with tarfile.open(fileobj=io.BytesIO(archive), mode='r:gz') as tar:
            data = tar.extractfile('package/cdn/index.js').read()
        if digest(data) != JS_SHA256:
            raise ValueError('distribution has an unexpected module hash')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    data = path.read_bytes()
    if digest(data) != JS_SHA256:
        raise ValueError('cached module hash mismatch')
    return data


def read_items(path):
    with ZipFile(path) as z:
        root = ET.fromstring(z.read('imsmanifest.xml'))
        items = {}
        for resource in root.findall(f'{CP}resources/{CP}resource[@type="imsqti_item_xmlv3p0"]'):
            data = z.read(resource.attrib['href'])
            item = ET.fromstring(data)
            key = item.attrib['identifier']
            if key in items:
                raise ValueError('repeated item ' + key)
            choices = item.findall(f'.//{Q}qti-choice-interaction/{Q}qti-simple-choice')
            items[key] = (data, [c.attrib['identifier'] for c in choices])
        return items


def check(args):
    from playwright.sync_api import sync_playwright

    module = load_player(args.cache, args.fetch)
    items = read_items(args.package)
    with args.responses.open(encoding='utf-8', newline='') as f:
        cases = list(csv.DictReader(f))
    if not cases or {c['item_id'] for c in cases} != set(items):
        raise ValueError('reference rows must cover each item in the package')
    keys = [(c['item_id'], tuple(c['selection'].split())) for c in cases]
    if len(keys) != len(set(keys)):
        raise ValueError('duplicate reference response')
    report = dict(player=PLAYER, version=VERSION, tarball=DIST, integrity='sha512-'+SRI,
                  absolute_score_tolerance=str(SCORE_TOLERANCE), module_sha256=digest(module),
                  package_sha256=digest(args.package.read_bytes()),
                  reference_sha256=digest(args.responses.read_bytes()), playwright=version('playwright'),
                  item_sha256={k:digest(data) for k,(data,_) in items.items()}, cases=[])

    def serve(route):
        # Fulfill every browser request from memory. No server or CDN needed.
        url = urlsplit(route.request.url)
        if url.hostname != 'player.test':
            return route.abort()
        if url.path == '/module.js':
            return route.fulfill(content_type='text/javascript', body=module)
        if url.path == '/':
            key = parse_qs(url.query)['item'][0]
            body = ('<!doctype html><html lang="en"><meta charset="utf-8">'
                    '<script type="module" src="/module.js"></script><qti-item>'
                    f'<item-container item-url="/item/{html.escape(key, quote=True)}"></item-container>'
                    '</qti-item></html>')
            return route.fulfill(content_type='text/html', body=body)
        if url.path.startswith('/item/') and url.path[6:] in items:
            return route.fulfill(content_type='application/xml', body=items[url.path[6:]][0])
        route.fulfill(status=404, body='')

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=str(args.chromium) if args.chromium else None)
        report['chromium'] = browser.version
        page = browser.new_page()
        page.route('**/*', serve)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        for case in cases:
            key = case['item_id']
            selection = case['selection'].split()
            page.goto(ORIGIN + '/?item=' + key)
            item = page.locator('qti-assessment-item')
            item.wait_for(state='attached')
            page.wait_for_function("""e => !!e.getOutcome?.('SCORE') &&
                [...e.querySelectorAll('qti-simple-choice')].every(c => !!c.shadowRoot)
            """, arg=item.element_handle())
            choice = page.locator('qti-simple-choice')
            identifiers = choice.evaluate_all('(xs) => xs.map(x => x.identifier)')
            if identifiers != items[key][1]:
                raise ValueError(f'{key}: player rendered unexpected choice IDs {identifiers}')
            for answer in selection:
                choice.nth(identifiers.index(answer)).click()
            observed = item.evaluate("""async e => {
                const valid = e.validate(false);
                const processed = e.processResponse();
                await e.updateComplete;
                // The outcome context propagates through Lit child updates.
                await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                const dialogs = [...e.querySelectorAll('qti-modal-feedback')]
                    .filter(f => {
                        const d = f.shadowRoot?.querySelector('dialog');
                        return d?.open && d.getClientRects().length > 0;
                    });
                return {valid, processed, response: e.getResponse('RESPONSE').value,
                    score: e.getOutcome('SCORE').value,
                    open_feedback: dialogs.map(f => f.querySelector('qti-content-body').innerText)};
            }""")
            actual = observed['response']
            answers = [] if actual is None else (actual if isinstance(actual, list) else [actual])
            error, score_matches = compare_score(case['source_score'], observed['score'])
            passed = (observed['valid'] and observed['processed'] and answers == selection
                      and score_matches
                      and '\n'.join(observed['open_feedback']) == case['visible_feedback'])
            report['cases'].append(dict(item=key, clicked=selection, expected_score=case['source_score'],
                                        expected_feedback=case['visible_feedback'], **observed,
                                        absolute_score_error=str(error) if error is not None else None,
                                        score_matches=score_matches, passed=passed))
        report['browser_errors'] = errors
        browser.close()
    report['passed'] = sum(c['passed'] for c in report['cases'])
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('package', type=Path)
    p.add_argument('responses', type=Path, help='reference CSV from press.py review --responses')
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--fetch', action='store_true', help='download and verify the pinned npm distribution once')
    p.add_argument('--chromium', type=Path, help='use a system Chromium instead of the Playwright installation')
    p.add_argument('-o','--output', type=Path, required=True)
    args = p.parse_args()
    for resource in (args.package, args.responses):
        if args.output.resolve() == resource.resolve():
            p.error('report destination must differ from inputs')
    report = check(args)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    cases = len(report['cases'])
    print(f"{PLAYER}@{VERSION} · Chromium {report['chromium']} · {report['passed']}/{cases} responses matched "
          f"· {len(report['browser_errors'])} browser errors · {args.output}")
    return int(report['passed'] != cases or bool(report['browser_errors']))


if __name__ == '__main__':
    raise SystemExit(main())
