"""Hash a declared production scope, excluding mutable reports and all evidence.

This is not a Git/canonical submission manifest. Root supplies that separately.
The output never hashes itself, metadata, owner reports, iterations or reviews.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    files = {ROOT/name for name in ('README.md','LICENSE','pyproject.toml','docs/design.md',
                                   'docs/design-v3.md','docs/references.md','docs/cooperation.md')}
    for folder, pattern in (('shutterwatch','*.py'),('tests','*.py'),('tools','*.py'),('examples','*.commands')):
        files.update((ROOT/folder).rglob(pattern))
    entries = [dict(path=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    bytes=path.stat().st_size) for path in sorted(files)]
    canonical = json.dumps(entries,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
    manifest = dict(version='1.1.0',rules=2,scope='declared production source, tests, tools, examples and stable docs',
        excludes=['project.json','docs/owner-report.md','docs/iterations.md','docs/history/**','docs/reviews/**',
                  'evidence/**','.runs/**','__pycache__/**','all manifest outputs'],
        file_count=len(entries),scope_sha256=hashlib.sha256(canonical).hexdigest(),files=entries)
    destination = ROOT/'evidence/v3/production-v1.1.0.json'
    destination.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({key:manifest[key] for key in ('version','rules','file_count','scope_sha256')}))


if __name__=='__main__':
    main()
