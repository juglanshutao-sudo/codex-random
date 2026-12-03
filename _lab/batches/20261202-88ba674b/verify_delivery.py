"""Check identity, evidence paths and source versions for this batch at a Git revision."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess

BATCH = '20261202-88ba674b'
HERE = PurePosixPath('_lab/batches') / BATCH


def git(*args):
    return subprocess.check_output(['git', *map(str, args)])


def read(ref, path):
    return git('show', f'{ref}:{path}')


def file_at(ref, path):
    if git('cat-file', '-t', f'{ref}:{path}').strip() != b'blob':
        raise ValueError(f'expected a file at {ref}:{path}')


def relative(project, link):
    import posixpath
    result = posixpath.normpath(posixpath.join(project, link))
    if posixpath.isabs(result) or result.startswith('../'):
        raise ValueError(f'link escapes repository: {link}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='HEAD')
    parser.add_argument('--coordination', required=True, help='locally fetched coordination commit')
    parser.add_argument('--catalog', action='store_true', help='also verify the normal delivery branch catalogue')
    args = parser.parse_args()
    ref = args.source
    briefs = json.loads(read(ref, HERE/'briefs.json'))
    ids = [b['project_id'] for b in briefs]
    if len(briefs) != 16 or len(set(ids)) != 16 or len({b['path'] for b in briefs}) != 16:
        raise ValueError('expected sixteen distinct slots and directories')
    catalog = {}
    if args.catalog:
        catalog = {r['path']: r for r in json.loads(read(ref, '_lab/catalog/projects.json'))}
    for i,b in enumerate(briefs, 1):
        slot = f'P{i:02}'
        p = b['path']
        raw = read(ref, p+'/project.json')
        meta = json.loads(raw)
        claim = json.loads(read(args.coordination, f'registry/{BATCH}/{slot}.json'))
        for key in ('batch_id','project_id','slot','owner'):
            if meta[key] != claim[key] or meta[key] != b.get(key,BATCH):
                raise ValueError(f'{slot}: {key} differs across project, brief, registry')
        if claim['project_path'] != p or meta['path'] != p or b['slot'] != slot:
            raise ValueError(f'{slot}: project path or slot differs')
        file_at(ref, relative(p,meta['demo']))
        file_at(ref, p+'/README.md')
        reviews = set(meta['reviews'])
        minimum = 3 if meta['research'] else 1
        if len(reviews) < minimum or meta['review'] not in reviews:
            raise ValueError(f'{slot}: review links missing')
        for review in reviews:
            file_at(ref,relative(p,review))
        # Source/evidence may be bound to an earlier commit; only metadata is added later.
        changes = git('diff','--name-only',meta['source_commit'],ref,'--',p).decode().splitlines()
        if set(changes) - {p+'/project.json'}:
            raise ValueError(f'{slot}: published files differ from source snapshot: {changes}')
        if args.catalog:
            row = catalog[p]
            if row['source_sha256'] != hashlib.sha256(raw).hexdigest() or row['project_id'] != ids[i-1]:
                raise ValueError(f'{slot}: catalogue record is stale')
        print(slot, meta['version'], meta['status'], len(reviews), meta['source_commit'][:12], p)


if __name__ == '__main__':
    main()
