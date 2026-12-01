"""Run a workshop revision in fresh files. Launch from any working directory."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess
import sys

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('output_directory',type=Path)
args=parser.parse_args()
out=args.output_directory.resolve()
out.mkdir(parents=True,exist_ok=True)
script=Path(__file__).with_name('press.py').resolve()

def run(*args):
    print('$ python3 press.py '+shlex.join(args),flush=True)
    r=subprocess.run([sys.executable,'-B',script,*args],cwd=out,text=True,capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr)
    if r.stdout:
        print(r.stdout,end='')
    return r.stdout

book='workshop.json'
run('new',book,'--theme','kitchen','--seed','rain')
run('trace',book,'L2')
run('vary',book,'2.1','那粒米，守的是谁的座位？','--why','第二次读到它，等待有了对象。')
run('edit',book,'L2','一粒米站在锅盖的缺口。')
run('trace',book,'L2')
run('read',book)
run('export',book,'workshop.html','--format','html')
run('export',book,'workshop-index.json','--format','index')
rows=json.loads((out/'workshop-index.json').read_text())
pair=[r for r in rows if r['source']=='L2']
assert [r['text'] for r in pair]==['一粒米站在锅盖的缺口。','那粒米，守的是谁的座位？']
assert len(rows)==16
print('Reopened export index: 16 positions; revised mother and pinned echo both present.')
