from pathlib import Path
from fractions import Fraction as F
import csv,itertools,json,math,statistics,subprocess
n=Path.cwd().name[-2:]
def rows(path): return list(csv.DictReader(Path(path).open()))
def rerun(path):
    r=subprocess.run(['python3','-B','plan.py',path,'--curve','--verify'],capture_output=True,text=True,check=True)
    return json.loads(r.stdout)
checks=rows('reproduction/checks.csv'); original=rows('evidence/registered/checks.csv')
assert len(checks)==17 and len(original)==14 and all(c in checks for c in original) and all(c['passed']=='True' for c in checks)
print('14 archived rows match, 3 new rows pass; raw.csv byte identity:',Path('evidence/registered/raw.csv').read_bytes()==Path('reproduction/raw.csv').read_bytes())
