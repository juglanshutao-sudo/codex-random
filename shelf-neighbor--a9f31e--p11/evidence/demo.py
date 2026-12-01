"""Run the public CLI on the original miniature collection; write JSON to stdout."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parents[1]
source = base/'examples/loans.csv'


def run(*args):
    raw = subprocess.check_output([sys.executable, str(base/'shelf.py'), *map(str,args)])
    return json.loads(raw)


with TemporaryDirectory() as d:
    folder = Path(d)
    initial, ledger, revised = (folder/i for i in ('initial','ledger','revised'))
    run('fit',source,initial,'--cutoff','2024-01-01')
    mark = run('mark',source,ledger,'e05')
    run('fit',source,revised,'--cutoff','2024-01-01','--ledger',ledger)
    print(json.dumps(dict(original_first=run('recommend',initial,'Aster','-k',1)[0],
                          correction=mark, corrected_first=run('recommend',revised,'Aster','-k',1)[0],
                          corrected_holdout=run('evaluate',revised,source,'-k',1)),indent=2))
