"""Reconstruct the editorial pause after four decisions and before repairing three lines."""
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[1]
ex = root/'examples'
out = Path(sys.argv[1])
def run(*args):
    return subprocess.run([sys.executable, str(root/'relay.py'), *map(str,args)], check=True,
                          text=True, capture_output=True).stdout
run('merge', ex/'baseline.json', out, ex/'kit.json', ex/'nell.json')
for key in ('word.A','I.1','envoi.profile','VII.1'):
    run('resolve',out,key,'--editor','Nell Ward','--author','Nell Ward')
print(run('status',out),end='')
