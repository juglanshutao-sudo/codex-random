"""Run all sixteen project suites, check release manifests and print the results."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def projects():
    paths = sorted(ROOT.glob('*--62de97--p??'), key=lambda path: path.name[-2:])
    if [int(p.name[-2:]) for p in paths] != list(range(1, 17)):
        raise ValueError('expected exactly P01 through P16 in project directories')
    return paths


def check_metadata(root, meta):
    expected = BATCH.name + '-' + root.name[-3:].upper()
    if meta['project_id'] != expected or meta['project_path'] != root.name:
        raise ValueError(f'identity mismatch in {root.name}')
    for relative in [meta['demo'], meta['review'], *meta['evidence']]:
        if not (root/relative).is_file():
            raise ValueError(f'missing {relative} in {root.name}')
    if len(set(meta['references'])) < 3:
        raise ValueError(f'{root.name} has fewer than three distinct references')
    reviewers = set(meta['initial_reviewers'])
    if meta['owner'] in reviewers or len(reviewers) < (3 if meta['exploration'] else 1):
        raise ValueError(f'check reviewer roles in {root.name}')
    if not (root/'reviews'/f"{meta['slot']}-final.md").is_file():
        raise ValueError(f'missing final review for {root.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--metadata-only', action='store_true')
    args = parser.parse_args()
    for root in projects():
        meta = json.loads((root/'project.json').read_text())
        check_metadata(root, meta)
        if args.metadata_only:
            continue
        cmd = ['node','test.js'] if meta['slot'] == 'P16' else [sys.executable,'-B','-m','unittest','-v']
        print(f"\n{meta['slot']} · {meta['title']}  {' '.join(cmd)}", flush=True)
        subprocess.run(cmd, cwd=root, check=True)
    print('Validated all 16 project records.')


if __name__ == '__main__':
    main()
