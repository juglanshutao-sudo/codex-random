"""Bundle only this batch from a Git revision, including its relative evidence links."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
RELATIVE = HERE.relative_to(ROOT).as_posix()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def build(ref, destination):
    commit = git('rev-parse', '--verify', ref+'^{commit}').decode().strip()
    candidates = json.loads(git('show', f'{commit}:{RELATIVE}/candidates.json'))
    slots = [row for row in candidates if row.get('slot')]
    assert len(slots) == len({row['slot'] for row in slots}) == 16
    directories = [f'{row["slug"]}--{BATCH.split("-",1)[1]}--{row["slot"].lower()}' for row in slots]
    directories.append(RELATIVE)
    if destination.exists():
        raise SystemExit('Destination already exists: '+str(destination))
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        archive = Path(temporary)/'batch.zip'
        with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as result:
            def write(name, contents):
                info = zipfile.ZipInfo(name)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o100644 << 16
                result.writestr(info, contents)
            for directory in directories:
                raw = git('archive', '--format=zip', f'{commit}:{directory}')
                with zipfile.ZipFile(io.BytesIO(raw)) as data:
                    for entry in data.infolist():
                        if not entry.is_dir():
                            write(directory+'/'+entry.filename, data.read(entry))
            entry = RELATIVE+'/index.html'
            write('index.html', f'<!doctype html><html lang="zh"><meta charset="utf-8"><title>自主研发实验室</title><meta http-equiv="refresh" content="0;url={entry}"><a href="{entry}">打开本批项目目录</a></html>')
            write('START.txt', f'批次 {BATCH}\n来源提交 {commit}\n在解压目录运行 python -m http.server 8090，然后打开 http://localhost:8090/ 。各作品页内列出运行方法。\n')
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            names = set(z.namelist())
            assert len(names) == len(z.namelist())
            for directory in directories[:-1]:
                m = json.loads(z.read(directory+'/project.json'))
                for name in [m['demo'], m['review'], 'README.md']:
                    assert directory+'/'+name in names
            assert {RELATIVE+'/index.html', RELATIVE+'/report.md'} <= names
        with archive.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        archive.rename(destination)
    print(f'{len(names)} files · {destination.stat().st_size} bytes · SHA256 {digest}\n{destination}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('destination', type=Path)
    p.add_argument('--ref', default='HEAD')
    args = p.parse_args()
    build(args.ref, args.destination.resolve())
