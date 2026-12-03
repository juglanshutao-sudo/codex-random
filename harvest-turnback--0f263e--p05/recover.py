#!/usr/bin/env python3
"""Carry one verified OAI recovery request into a standalone, immutable ZIP checkpoint."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import xml.etree.ElementTree as ET

from capture import get
from turnback import audit, InputError, request_params, require, source

def utc_now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def save_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def store_xml(stage, original):
    """Snapshot source bytes. Duplicate files share one content-addressed member."""
    raw = original.read_bytes()
    relative = Path('raw') / (sha256(raw).hexdigest() + '.xml')
    dst = stage / relative
    if not dst.exists():
        dst.write_bytes(raw)
    return relative.as_posix()


def snapshot(manifest, stage):
    spec = json.loads(manifest.read_text(encoding='utf-8'))
    folder = manifest.parent
    spec['identify'] = store_xml(stage, folder / spec['identify'])
    for window in spec['windows']:
        for page in window['pages']:
            page['response'] = store_xml(stage, folder / page['response'])
    save_json(stage / 'journal.json', spec)
    return spec


def recover(manifest, destination, reply=None, observed_url=None, clock=None, next_until=None):
    require(bool(reply) == bool(observed_url), 'supply --reply with its independent --request-url')
    require(not os.path.lexists(destination), 'output bundle already exists')
    require(reply or clock is None, 'live recovery uses the current UTC clock')
    with TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / 'bundle'
        (stage / 'raw').mkdir(parents=True)
        spec = snapshot(manifest, stage)
        journal = stage / 'journal.json'
        decision_time = clock or utc_now()
        before = audit(journal, decision_time, next_until)
        expected_url = before['next_request']
        require(expected_url, 'window is complete; supply --next-until to open its inclusive successor')
        base = before['repository']['baseURL']
        http_status = None
        if reply:
            require(request_params(base, observed_url) == request_params(base, expected_url),
                    'the recorded GET differs from the proposed recovery request')
        else:
            observed_url = expected_url
            reply = Path(temp) / 'incoming.xml'
            http_status = get(observed_url, reply, list_base=base)
        retained = store_xml(stage, reply)
        _, digest, response_time = source(stage / retained)
        last = before['windows'][-1]
        if last['coverage_commit']:
            spec['windows'].append({'from':before['checkpoint']['until'], 'until':next_until, 'pages':[]})
            reason = 'advance'
        else:
            reason = last['state']
        entry = {'url':observed_url, 'response':retained}
        if http_status is not None:
            entry['http_status'] = http_status
        spec['windows'][-1]['pages'].append(entry)
        save_json(journal, spec)
        after = audit(journal, max(decision_time, response_time))
        save_json(stage / 'receipt.json', after)
        accepted = after['windows'][-1]['pages'][-1]
        transfer = dict(decision_time=decision_time, action=reason, request_url=observed_url,
                        response_sha256=digest, response_date=response_time, page=accepted,
                        prior_checkpoint=before['checkpoint'], checkpoint=after['checkpoint'],
                        state=after['windows'][-1]['state'], next_request=after['next_request'],
                        unique_versions_before=len(before['changes']), unique_versions_after=len(after['changes']),
                        conflict_groups_before=len(before['conflicts']), conflict_groups_after=len(after['conflicts']))
        save_json(stage / 'transfer.json', transfer)
        archive = Path(temp) / 'recovery.zip'
        with ZipFile(archive, 'w', compression=ZIP_DEFLATED) as z:
            for path in sorted(stage.rglob('*')):
                if path.is_file():
                    z.write(path, path.relative_to(stage).as_posix())
        # Atomic, create-only publication also protects source/output aliases and concurrent writers.
        os.link(archive, destination)
    return transfer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('journal', type=Path)
    parser.add_argument('--out', type=Path, required=True, help='fresh output .zip')
    parser.add_argument('--reply', type=Path, help='locally saved XML; otherwise perform one GET')
    parser.add_argument('--request-url', help='actual GET URL associated with --reply')
    parser.add_argument('--as-of', help='historical decision time for an offline replay')
    parser.add_argument('--next-until', help='upper bound of the successor to a closed window')
    args = parser.parse_args()
    try:
        transfer = recover(args.journal, args.out, args.reply, args.request_url, args.as_of, args.next_until)
        print(json.dumps(transfer, ensure_ascii=False, indent=2))
    except (OSError, TypeError, KeyError, ValueError, ET.ParseError) as exc:
        parser.exit(2, f'recovery not published: {exc}\n')


if __name__ == '__main__':
    main()
