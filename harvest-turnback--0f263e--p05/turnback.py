#!/usr/bin/env python3
"""Reconcile a local OAI-PMH ListRecords journal and emit an audit receipt."""
import argparse
from collections import defaultdict
from datetime import date, datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qsl, urlencode, urlsplit
import xml.etree.ElementTree as ET

OAI = '{http://www.openarchives.org/OAI/2.0/}'
DAY = 'YYYY-MM-DD'
SECOND = 'YYYY-MM-DDThh:mm:ssZ'


class InputError(ValueError):
    """The journal cannot support the proposed coverage claim."""


def require(condition, message):
    if not condition:
        raise InputError(message)


def stamp(value):
    if isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        date.fromisoformat(value)
        return DAY
    if isinstance(value, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', value):
        datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ')
        return SECOND
    raise InputError(f'invalid UTC datestamp {value!r}')


def one(elem, tag, optional=False):
    matches = elem.findall(OAI + tag)
    if optional and not matches:
        return None
    require(len(matches) == 1, f'expected one {tag} in {elem.tag}')
    return matches[0]


def field(elem, tag):
    value = one(elem, tag).text
    require(value and value.strip() == value, f'invalid {tag}')
    return value


def parse_source(raw):
    root = ET.fromstring(raw)
    require(root.tag == OAI + 'OAI-PMH', 'incorrect OAI namespace or root')
    response_date = field(root, 'responseDate')
    require(stamp(response_date) == SECOND, 'responseDate needs seconds')
    return root, sha256(raw).hexdigest(), response_date


def source(path):
    return parse_source(path.read_bytes())


def validate_list_envelope(root, base, params, http_status=None):
    """Verify the OAI error in its actual request and transport context."""
    errors = root.findall(OAI + 'error')
    echo = one(root, 'request')
    require(echo.text == base, 'response echoes another repository')
    require(echo.attrib == params or (errors and not echo.attrib), 'response arguments differ from request')
    if http_status is not None:
        require(type(http_status) is int and (200 <= http_status < 300 or http_status in (400, 422)),
                f'unsupported HTTP status {http_status!r}')
        require(http_status < 300 or errors, 'HTTP error response lacks an OAI protocol error')
    if errors:
        allowed = ['responseDate', 'request', 'error']
        require([node.tag for node in root] == [OAI + tag for tag in allowed],
                'invalid OAI error envelope or mixed success and error')
        error = errors[0]
        require(set(error.attrib) == {'code'} and not len(error), 'invalid protocol error element')
        code = error.get('code')
        expected = 'badResumptionToken' if 'resumptionToken' in params else 'noRecordsMatch'
        require(params.get('verb') == 'ListRecords' and code == expected,
                f'unresolved protocol error {code!r} for this request')
        return code
    require([node.tag for node in root] == [OAI + tag for tag in ('responseDate', 'request', 'ListRecords')],
            'invalid ListRecords envelope')
    return None


def identify(path):
    root, _, _ = source(path)
    ident = one(root, 'Identify')
    base = field(ident, 'baseURL')
    request = one(root, 'request')
    require(request.attrib == {'verb': 'Identify'} and request.text == base, 'Identify request/base mismatch')
    require(field(ident, 'protocolVersion') == '2.0', 'requires OAI-PMH 2.0')
    granularity = field(ident, 'granularity')
    deleted = field(ident, 'deletedRecord')
    require(granularity in (DAY, SECOND) and deleted in ('no', 'transient', 'persistent'),
            'unsupported Identify declarations')
    return dict(baseURL=base, repositoryName=field(ident, 'repositoryName'),
                granularity=granularity, deletedRecord=deleted)


def request_url(base, params):
    return base + ('&' if '?' in base else '?') + urlencode(params)


def request_params(base, url):
    target, repo = urlsplit(url), urlsplit(base)
    require((target.scheme, target.netloc, target.path, target.fragment) ==
            (repo.scheme, repo.netloc, repo.path, ''), 'request is for another repository')
    pairs = parse_qsl(target.query, keep_blank_values=True, strict_parsing=True, errors='strict')
    for fixed in parse_qsl(repo.query, keep_blank_values=True):
        require(fixed in pairs, 'missing repository base URL argument')
        pairs.remove(fixed)
    params = dict(pairs)
    require(len(params) == len(pairs), 'duplicate request arguments')
    return params


def initial(scope, window, granularity):
    params = {'verb': 'ListRecords', 'metadataPrefix': scope['metadataPrefix']}
    if 'set' in scope:
        params['set'] = scope['set']
    require(('from' in window) == ('until' in window), 'supply both date bounds or neither')
    if 'from' in window:
        start, end = window['from'], window['until']
        unit = stamp(start)
        require(unit == stamp(end) and (unit == DAY or unit == granularity), 'unsupported/mixed date granularity')
        require(start <= end, 'reversed interval')
        params.update({'from': start, 'until': end})
    return params


def record_version(record, repo, window, selected_set):
    head = one(record, 'header')
    identifier, date_value = field(head, 'identifier'), field(head, 'datestamp')
    require(stamp(date_value) == repo['granularity'], 'header has incorrect native granularity')
    if 'from' in window:
        when = date_value[:len(window['until'])]
        require(window['from'] <= when <= window['until'], f'{identifier} falls outside the window')
    status = head.get('status')
    require(status in (None, 'deleted'), 'invalid header status')
    sets = sorted({e.text for e in head.findall(OAI + 'setSpec') if e.text})
    if selected_set:
        require(any(s == selected_set or s.startswith(selected_set + ':') for s in sets),
                f'{identifier} has no membership in the requested set {selected_set!r}')
    metadata = one(record, 'metadata', optional=True)
    if status == 'deleted':
        require(repo['deletedRecord'] != 'no', 'deleted header contradicts Identify deletedRecord=no')
        require(metadata is None and not record.findall(OAI + 'about'), 'deleted record with metadata or about')
        payload = None
    else:
        require(metadata is not None and len(metadata) == 1, 'live record needs one metadata root')
        payload = ET.canonicalize(ET.tostring(metadata[0], encoding='unicode').strip(),
                                  rewrite_prefixes=True)
    fingerprint = json.dumps([status, sets, payload], ensure_ascii=False).encode()
    return identifier, date_value, ('delete' if status else 'upsert'), sha256(fingerprint).hexdigest()


def process_window(folder, scope, repo, window, number, as_of, observations):
    start = initial(scope, window, repo['granularity'])
    base = repo['baseURL']
    expected, attempt = start, 1
    seen, tokens, pages = set(), set(), []
    state, expiry, first_date = 'start', None, None
    previous_date = None
    bounded = 'until' in window
    for index, entry in enumerate(window['pages'], 1):
        ref = {'window': number, 'page': index, 'attempt': attempt}
        try:
            params = request_params(base, entry['url'])
            root, digest, response_date = source(folder / entry['response'])
            code = validate_list_envelope(root, base, params, entry.get('http_status'))
            signature = (tuple(sorted(params.items())), digest)
            if signature in seen and not (state == 'restart' and params == start):
                pages.append(dict(ref, outcome='duplicate-page', sha256=digest))
                continue
            # Historical token continuations remain valid when the whole log is
            # replayed later. Only an actual new initial request opens a retry.
            require(response_date <= as_of, 'responseDate is later than the replay clock')
            require(previous_date is None or previous_date <= response_date,
                    'responseDate goes backwards within this window')
            previous_date = response_date
            expired_before_retry = state == 'continue' and expiry and response_date >= expiry
            if params == start and (state in ('restart', 'unsettled-restart') or expired_before_retry):
                attempt += 1
                ref['attempt'] = attempt
                seen, tokens = set(), set()
                expiry, first_date, expected = None, None, start
            require(expected is not None and params == expected, 'request does not match expected chain')
            if not first_date:
                first_date = response_date
            page = dict(ref, sha256=digest, response_date=response_date)
            seen.add(signature)
            if 'http_status' in entry:
                page['http_status'] = entry['http_status']
            if code:
                page['errors'] = [code]
                if code == 'noRecordsMatch':
                    state, expected = 'empty', None
                else:
                    state, expected = 'restart', start
            else:
                listing = one(root, 'ListRecords')
                records = listing.findall(OAI + 'record')
                require(records, 'successful ListRecords needs records')
                for record in records:
                    observations[record_version(record, repo, window, scope.get('set'))].append(ref.copy())
                token = one(listing, 'resumptionToken', optional=True)
                require(token is not None or params == start, 'continuation missing terminal token element')
                require(token is None or not len(token), 'invalid token element')
                value = token.text if token is not None else None
                page['record_count'] = len(records)
                if token is not None:
                    page['token_attributes'] = dict(token.attrib)
                if value:
                    require(value not in tokens, 'resumptionToken cycle')
                    tokens.add(value)
                    expiry = token.get('expirationDate')
                    require(expiry is None or stamp(expiry) == SECOND, 'invalid token expirationDate')
                    state, expected = 'continue', {'verb': 'ListRecords', 'resumptionToken': value}
                else:
                    state, expected = 'terminal', None
            if state in ('empty', 'terminal') and bounded and window['until'] >= first_date[:len(window['until'])]:
                state, expected = 'unsettled-restart', start
            pages.append(dict(page, outcome=state))
        except (InputError, KeyError, TypeError, OSError, ET.ParseError, ValueError) as exc:
            raise InputError(f'window {number}, page {index}: {exc}') from exc

    if state == 'continue' and expiry and as_of >= expiry:
        state, expected = 'expired-restart', start
    committed = bounded and state in ('empty', 'terminal')
    return dict(window=number, bounds={k: window[k] for k in ('from', 'until') if k in window},
                state=state, coverage_commit=committed,
                accepted_attempt=attempt if committed else None, pages=pages,
                next_request=request_url(base, expected) if expected else None)


def audit(manifest, as_of, next_until=None):
    require(stamp(as_of) == SECOND, '--as-of needs UTC seconds')
    spec = json.loads(manifest.read_text())
    folder = manifest.parent
    repo = identify(folder / spec['identify'])
    scope = spec['scope']
    require(isinstance(scope, dict) and set(scope) in ({'metadataPrefix'}, {'metadataPrefix', 'set'})
            and all(isinstance(v, str) and v for v in scope.values()), 'invalid stream scope')
    identity = dict(baseURL=repo['baseURL'], **scope)
    prior = spec.get('checkpoint')
    watermark = None
    if prior is not None:
        require(prior['scope'] == identity, 'previous checkpoint belongs to another stream')
        watermark = prior['until']
        require(stamp(watermark) in (repo['granularity'], DAY), 'checkpoint precision unsupported')
        require(watermark < as_of[:len(watermark)], 'previous checkpoint has not settled at the replay clock')
    observations, receipts = defaultdict(list), []
    require(isinstance(spec['windows'], list) and spec['windows'], 'at least one window required')
    for number, window in enumerate(spec['windows'], 1):
        require(isinstance(window, dict) and set(window) <= {'from','until','pages'}
                and isinstance(window.get('pages'), list), 'invalid window fields')
        if receipts:
            require(receipts[-1]['coverage_commit'], 'cannot skip an incomplete preceding window')
        if watermark is not None:
            require('from' in window and stamp(window['from']) == stamp(watermark)
                    and window['from'] <= watermark <= window['until'],
                    'window must overlap the checkpoint at the same precision and extend through it')
        receipt = process_window(folder, scope, repo, window, number, as_of, observations)
        if receipt['coverage_commit']:
            watermark = window['until']
        receipts.append(receipt)
    next_url = receipts[-1]['next_request']
    if next_until is not None:
        require(receipts[-1]['coverage_commit'], '--next-until requires a newly completed window')
        require(stamp(next_until) == stamp(watermark), 'next window changes granularity')
        params = initial(scope, {'from': watermark, 'until': next_until}, repo['granularity'])
        next_url = request_url(repo['baseURL'], params)
    changes, grouped = [], defaultdict(list)
    for (identifier, datestamp, action, digest), refs in sorted(observations.items()):
        committed = any(receipts[r['window']-1]['accepted_attempt'] == r['attempt'] for r in refs)
        changes.append(dict(identifier=identifier, datestamp=datestamp, action=action,
                            fingerprint=digest, in_completed_attempt=committed, seen=refs))
        grouped[(identifier, datestamp)].append(digest)
    conflicts = [dict(identifier=i, datestamp=d, fingerprints=variants)
                 for (i,d), variants in grouped.items() if len(variants) > 1]
    return dict(schema=1, repository=repo, scope=identity, as_of=as_of, windows=receipts,
                checkpoint=dict(scope=identity, until=watermark) if watermark else None,
                changes=changes, conflicts=conflicts, next_request=next_url)


def write_receipt(manifest, out, content):
    # Keep raw evidence even when a different pathname resolves to its inode.
    spec = json.loads(manifest.read_text())
    inputs = [manifest, manifest.parent / spec['identify']]
    inputs.extend(manifest.parent / p['response'] for w in spec['windows'] for p in w['pages'])
    if out.exists():
        require(not any(out.samefile(path) for path in inputs), 'output aliases the journal or source XML')
    tmp = None
    try:
        with NamedTemporaryFile('w', encoding='utf-8', dir=out.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(content)
        tmp.replace(out)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--as-of', help='UTC replay clock, defaults to now')
    parser.add_argument('--next-until', help='cutoff for a following inclusive window')
    parser.add_argument('--out', type=Path, help='save JSON receipt (default: stdout)')
    args = parser.parse_args()
    as_of = args.as_of or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        result = audit(args.manifest, as_of, args.next_until)
        output = json.dumps(result, indent=2, ensure_ascii=False) + '\n'
        if args.out:
            write_receipt(args.manifest, args.out, output)
        else:
            sys.stdout.write(output)
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as exc:
        parser.exit(2, f'journal rejected: {exc}\n')


if __name__ == '__main__':
    main()
