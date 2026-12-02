"""Bound GitHub tree requests without rereading a large transfer for each slice."""
import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('transfer')
    parser.add_argument('output')
    args = parser.parse_args()
    transfer = json.loads(Path(args.transfer).read_text())
    entries = transfer['entries'] + transfer.get('attached_entries', [])
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    groups = []
    group = []
    length = 0
    for entry in entries:
        encoded = json.dumps(entry, ensure_ascii=False, separators=(',', ':'))
        size = len(encoded.encode('utf-16-le')) // 2
        if group and length + size > 600000:
            groups.append(group)
            group = []
            length = 0
        group.append(entry)
        length += size
    if group:
        groups.append(group)
    manifest = {key: transfer[key] for key in ('base_commit', 'base_tree', 'target_commit', 'target_tree')}
    manifest['expected_tree'] = transfer.get('uploaded_projection_tree', transfer['inline_tree'])
    manifest['remaining'] = len(transfer['pending_blobs']) - len(transfer.get('attached_entries', []))
    manifest['groups'] = []
    for number, group in enumerate(groups):
        path = output / f'group-{number:03d}.json'
        text = json.dumps(group, ensure_ascii=False, separators=(',', ':'))
        path.write_text(text)
        manifest['groups'].append({'file': str(path.resolve()), 'characters': len(text), 'entries': len(group)})
    (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest))


if __name__ == '__main__':
    main()
