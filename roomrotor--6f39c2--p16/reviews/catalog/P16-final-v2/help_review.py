import os
from pathlib import Path
import subprocess
import sys

root=Path(sys.argv[1]); commands=['', 'solve','audit','verify','census','verify-census'];count=0
for codec in ['utf-8','cp1252','ascii']:
    for cmd in commands:
        args=[sys.executable,str(root/'roomrotor.py')]+([cmd] if cmd else [])+['--help']
        r=subprocess.run(args,capture_output=True,env={**os.environ,'PYTHONIOENCODING':codec,'PYTHONDONTWRITEBYTECODE':'1'})
        assert r.returncode==0 and not r.stderr,(codec,cmd,r.returncode,r.stderr[-300:]); body=r.stdout.decode('utf-8');assert 'usage:' in body and ('偏好' in body if cmd else '搭档' in body),(codec,cmd,body)
        count+=1
print(f'{count} help subprocesses: UTF-8 Chinese usage with no stderr for root and five subcommands under three pipe codecs.')
