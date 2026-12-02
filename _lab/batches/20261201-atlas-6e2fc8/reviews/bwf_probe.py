import csv,json,shutil,subprocess,tempfile
from pathlib import Path
project=next(Path.cwd().glob('bext-ledger--*'))
with tempfile.TemporaryDirectory() as name:
    d=Path(name)
    shutil.copytree(project/'examples/pier/delivery',d/'delivery')
    book=project/'examples/pier.csv'
    with book.open() as f:
        rows=list(csv.DictReader(f))
    print('ledger IDs', [(r['path'],r['originator_reference']) for r in rows])
    target=next(r for r in rows if (d/'delivery'/r['path']).is_file())
    (d/'delivery'/target['path']).write_bytes(b'bad')
    p=subprocess.run(['python3','-B',str(project/'ledger.py'),'audit',str(book),str(d/'delivery')],capture_output=True,text=True)
    o=json.loads(p.stdout)
    print('damaged-on-path',target['path'],p.returncode,[i for i in o['assets'] if i['reference']==target['originator_reference']],o['read_errors'])
