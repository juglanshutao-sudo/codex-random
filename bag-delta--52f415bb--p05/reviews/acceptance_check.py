"""Independent local BagIt fixtures and receipt verification. Run from project root."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

def check(old, new, *args):
    proc = subprocess.run([sys.executable, '-B', 'bag_delta.py', str(old), str(new), *map(str, args)], text=True, capture_output=True)
    return proc.returncode, json.loads(proc.stdout) if '--json' in args else proc.stdout

def bag(root, pairs, algo):
    root.mkdir()
    (root/'data').mkdir()
    (root/'bagit.txt').write_bytes(b'BagIt-Version: 1.0\r\nTag-File-Character-Encoding: ISO-8859-1\r\n')
    lines=[]
    for name, data in pairs:
        (root/'data'/name).write_bytes(data)
        wire=name.replace('%','%25').replace('\r','%0D')
        lines.append(hashlib.new(algo,data).hexdigest().upper()+'\tdata/'+wire)
    (root/f'manifest-{algo}.txt').write_bytes(('\r'.join(lines)+'\r').encode('latin1'))

def main():
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        old=p/'old'; new=p/'new'; report=p/'receipt.json'
        olditems=[('X',b'1'),('é%0A\r',b'1'),('Y',b'2'),('keep',b'')]
        newitems=[('X',b'2'),('é%0A\r',b'1'),('B',b'1'),('C',b'1'),('keep',b'')]
        bag(old,olditems,'sha512'); bag(new,newitems,'sha256')
        rc,_=check(old,new,'-o',report); assert rc==1
        result=json.loads(report.read_text())['comparison']
        assert result['payload_paths']['unchanged_count']==2
        assert len(result['payload_paths']['changed'])==1
        groups={g['kind']:g for g in result['content_groups']}
        assert groups['duplicate_content']['copy_count_change']==1
        assert groups['unique_relocation_candidate']['before']==['data/Y']
        pre=report.read_bytes()
        (new/'data'/'X').write_bytes(b'3')
        rc, body=check(old,new,'--json');assert rc==2 and body['comparison'] is None
        (new/'data'/'X').write_bytes(b'2');rc,_=check(old,new,'-o',report)
        assert rc==1 and report.read_bytes()==pre
        print('cross-algorithm: exit=1 unchanged=2 changed=1 duplicates=2->3; corrupted exit=2; recovered receipt identical')
        loc=Path('examples/loc-basic')
        f=p/'fetch';shutil.copytree(loc,f)
        (f/'fetch.txt').write_text('https://archive.example/extra 12 data/extra\n')
        rc, body=check(f,loc,'--json')
        print(f'fetch missing: exit={rc} approved={body["before"]["checks_passed"]} comparison_suppressed={body["comparison"] is None}')
        (f/'fetch.txt').write_text('https://archive.example/hello 6 data/hello.txt\n')
        rc,body=check(f,loc,'--json')
        print(f'fetch materialized: exit={rc} approved={body["before"]["checks_passed"]}')
        assert rc==0
if __name__=='__main__':
    main()
