"""Track ownership by content, preflight destinations and restore interrupted I/O."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

MANIFEST='.atlas-files.json'
OUTPUT=re.compile(r'(?:index\.html|routes\.json|tuning-[1-6](?:\.wav|-(?:written|sound)\.musicxml))\Z')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@contextmanager
def locked(out):
    key=hashlib.sha256(str(out.resolve()).encode()).hexdigest()
    p=Path(tempfile.gettempdir())/('scordatura-build-'+key+'.lock')
    with p.open('a+b') as f:
        if os.name=='nt':
            import msvcrt
            if not f.tell():
                f.write(b'0')
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name=='nt':
                f.seek(0)
                msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(f,fcntl.LOCK_UN)


def prior_ownership(out, staged, legacy):
    marker=out/MANIFEST
    if marker.is_symlink():
        raise ValueError('输出清单为符号链接，请选择独立目录')
    if marker.exists():
        d=json.loads(marker.read_text(encoding='utf-8'))
        if not isinstance(d,dict) or d.get('format')!='open-string-atlas/1' or not isinstance(d.get('files'),dict):
            raise ValueError('同名清单不属于本谱台')
        files=d['files']
        if any(not OUTPUT.fullmatch(k) or not isinstance(v,str) or not re.fullmatch('[a-f0-9]{64}',v) for k,v in files.items()):
            raise ValueError('无效的输出清单')
        return files
    return legacy(out,staged)


def publish(out,staged,legacy):
    names=[p.name for p in staged.iterdir() if p.is_file()]
    with locked(out):
        old=prior_ownership(out,staged,legacy)
        hashes={k:digest(staged/k) for k in names}
        touched=sorted(set(hashes)|set(old))
        for k in touched:
            p=out/k
            if p.is_symlink() or (p.exists() and (not p.is_file() or k not in old or old[k]!=digest(p))):
                raise ValueError(f'保留已有文件 {p.name}：其内容与上次导出不符，请选用其他目录或移走该文件')
        (staged/MANIFEST).write_text(json.dumps({'format':'open-string-atlas/1','files':hashes},indent=2)+'\n')
        backup=staged/'previous'
        backup.mkdir()
        made,moved=[],[]
        try:
            for k in touched+[MANIFEST]:
                dest=out/k
                if dest.exists():
                    dest.replace(backup/k)
                    moved.append(k)
                if (staged/k).is_file():
                    (staged/k).replace(dest)
                    made.append(k)
        except BaseException:
            for k in reversed(made):
                (out/k).unlink()
            for k in moved:
                (backup/k).replace(out/k)
            raise
