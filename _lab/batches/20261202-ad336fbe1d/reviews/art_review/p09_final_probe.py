"""Re-enter this reviewer's own V1 game and operate V3 rescue and replay via the CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import fitz
h=Path(__file__).resolve().parent
p=h.parents[4]/'turntable-supper--ad33--p09'
moves=json.loads((h/'p09-probe.json').read_text())['ferry']['moves']
def run(args,feed=''):
    proc=subprocess.run([sys.executable,'-B',p/'table.py',*map(str,args)],input=feed,text=True,capture_output=True)
    return dict(code=proc.returncode,stdout=proc.stdout,stderr=proc.stderr)
def inputs(moves):
    return ''.join(f'{a} {b}\n' for a,b in moves)
r={}
with tempfile.TemporaryDirectory() as t:
    w=Path(t);src=w/'reviewer.json';saved=w/'rescued.json';alt=w/'different.json'
    r['game']=run(['play','ferry','--save',src], inputs(moves)+'r\n')
    assert '第 4 回落筷后，全桌已无胜解' in r['game']['stdout'] and '芋芋' in r['game']['stdout']
    original=src.read_bytes()
    r['review']=run(['review','ferry',src,'--save-win',saved])
    win=json.loads(saved.read_text())['moves']
    assert moves[:3]==win[:3] and moves[3]!=win[3]
    r['actual_first_changed_move']=[moves[3],win[3]]
    r['paper']=run(['review','ferry','--paper'],'10 11\n'+inputs(moves))
    assert '请重录这一行' in r['paper']['stdout'] and '第 4 回落筷后' in r['paper']['stdout']
    r['resumed']=run(['play','ferry','--after',src,'--through',3],inputs(win[3:]))
    assert '全桌达标' in r['resumed']['stdout']
    r['replay']=run(['replay','ferry',saved])
    assert '全桌达标' in r['replay']['stdout']
    r['overwrite_attempt']=run(['review','ferry',src,'--save-win',src])
    assert r['overwrite_attempt']['code']==2 and src.read_bytes()==original
    old=saved.read_bytes()
    r['unknown']=run(['review','ferry',src,'--save-win',saved,'--nodes',1])
    assert r['unknown']['code']==3 and '未知' in r['unknown']['stdout'] and saved.read_bytes()==old
    # Construct another player's loss at a different decision without trusting a bundled counterexample.
    for rotate in (2,1,0,-1,-2):
        if rotate == win[-1][1]:continue
        candidate=win[:-1]+[[win[-1][0],rotate]]
        run(['play','ferry','--save',alt], inputs(candidate))
        grade=run(['replay','ferry',alt])
        if '本桌未齐' in grade['stdout']:
            r['different_moves']=candidate
            r['different_review']=run(['review','ferry',alt])
            assert '第 9 回落筷后，全桌已无胜解' in r['different_review']['stdout']
            break
    assert 'different_review' in r
with fitz.open(p/'print'/'supper-a4.pdf') as d:
    r['paper_last_seats']=[line for line in d[4].get_text().splitlines() if '末亮' in line]
print(json.dumps(r,indent=2,ensure_ascii=False))
