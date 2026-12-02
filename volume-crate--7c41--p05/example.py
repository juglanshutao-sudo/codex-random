"""Exercise the actual CLI with real files in a disposable directory."""
from pathlib import Path
from subprocess import run
import hashlib
import json
import os
import sys
import tempfile

CLI = str(Path(__file__).with_name('crate.py').resolve())


def exercise(d):
    os.chdir(d)
    src = Path('incoming')
    (src/'nested'/'empty').mkdir(parents=True)
    for i,size in enumerate([6,5,3,2,2,2,0]):
        (src/'nested'/f'leaf {i}.txt').write_bytes(bytes([65+i])*size)

    def cli(*args, ok=True):
        p = run([sys.executable, CLI, *map(str,args)],capture_output=True,text=True)
        assert p.returncode == (0 if ok else 2), (args,p.stdout,p.stderr)
        print('$',*args, '\n ', (p.stdout or p.stderr).strip())
        if ok:
            return json.loads(p.stdout)
    cli('plan',src,'catalog.json','--capacity',10)
    cli('pack','catalog.json',src,'crate')
    cli('verify','catalog.json','crate')
    receipt = cli('verify','catalog.json','crate/VOL-0002','--volume',2)
    entries = json.loads(Path('catalog.json').read_text())['files']
    assert receipt['checked_volume_ids'] == [2]
    assert receipt['files'] == sum(item['volume'] == 2 for item in entries)
    reserved = src/'COM¹.txt'
    reserved.touch()
    cli('plan',src,'reserved.json','--capacity',10,ok=False)
    reserved.unlink()
    cli('restore','catalog.json','crate','output')
    def tree(folder):
        return {p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
                for p in folder.rglob('*')}
    assert tree(src) == tree(Path('output'))
    print('Original and restored trees match independently, including the empty directory.')
    cli('restore','catalog.json','crate','output',ok=False)
    obj = next(Path('crate/VOL-0001/objects').iterdir())
    original=obj.read_bytes()
    obj.write_bytes(b'?' + original)
    cli('verify','catalog.json','crate',ok=False)
    cli('restore','catalog.json','crate','broken-output',ok=False)
    assert not Path('broken-output').exists()
    obj.write_bytes(original)
    extra = Path('crate/VOL-0001/objects/extra')
    extra.touch()
    cli('verify','catalog.json','crate',ok=False)
    extra.unlink()
    (src/'added').touch()
    cli('pack','catalog.json',src,'stale',ok=False)
    assert not Path('stale').exists()
    cli('plan',src,'oversize.json','--capacity',7,'--unit',4,ok=False)
    cli('plan',src,src/'plan.json','--capacity',10,ok=False)
    (src/'link').symlink_to('added')
    cli('plan',src,'links.json','--capacity',10,ok=False)
    (src/'link').unlink()
    (src/'ADDED').touch()
    cli('plan',src,'alias.json','--capacity',10,ok=False)
    tamper=json.loads(Path('catalog.json').read_text())
    tamper['files'][0]['path']='../escape'
    Path('tampered.json').write_text(json.dumps(tamper))
    cli('restore','tampered.json','crate','escape-output',ok=False)
    assert not Path('escape-output').exists()
    Path('empty').mkdir()
    cli('plan','empty','empty.json','--capacity',1)
    cli('pack','empty.json','empty','empty-crate')
    cli('restore','empty.json','empty-crate','empty-out')
    assert list(Path('empty-out').iterdir())==[]
    print('All checks passed.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        exercise(folder)
