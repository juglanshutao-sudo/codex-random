"""Find the last salvageable prefix of the reviewer's failed supper, using released CLI."""
import json,subprocess,sys,tempfile
from pathlib import Path
h=Path(__file__).resolve().parent
p=h.parents[4]/'turntable-supper--ad33--p09'
moves=json.loads((h/'p09-probe.json').read_text())['ferry']['moves']
rows=[]
with tempfile.TemporaryDirectory() as t:
    work=Path(t)/'moves.json'
    for i in range(7):
        inp=''.join(f'{a} {b}\n' for a,b in moves[:i])+'q\n'
        subprocess.run([sys.executable,'-B',p/'table.py','play','ferry','--save',work],input=inp,text=True,check=True,capture_output=True)
        proc=subprocess.run([sys.executable,'-B',p/'table.py','solve','ferry','--after',work,'--nodes','120000'],capture_output=True,text=True)
        rows.append({'prefix':i,'choice':moves[i-1] if i else None,'exit':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr})
print(json.dumps(rows,indent=2,ensure_ascii=False))
