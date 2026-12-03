"""Test the printed rules using a seat-oriented table, with two-turn lookahead."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import fitz

HERE = Path(__file__).resolve().parent
P = HERE.parents[4] / 'turntable-supper--ad33--p09'
def run(args, text=None):
    return subprocess.run([sys.executable,'-B',str(P/'table.py'),*map(str,args)],input=text,text=True,capture_output=True)
def transitions(state, menu, turn):
    table, bowls = state
    empty = sorted(w for w, food in table if food is None)
    for choice in ((1,2,3) if empty else (0,)):
        loaded=copy.deepcopy(table)
        if choice:
            for cell in loaded:
                if cell[0] == empty[0]:
                    cell[1] = menu['offers'][turn][choice-1][:]
        for rotation in (0,-1,1,-2,2):
            after=copy.deepcopy(loaded[-rotation:]+loaded[:-rotation])
            fed=copy.deepcopy(bowls)
            for seat in menu['lights'][turn]:
                item=after[seat-1][1]
                fed[seat-1].append(item[0] if item else '空')
                if item:
                    item[1]-=1
                    if item[1]==0:after[seat-1][1]=None
            yield (choice,rotation),(after,fed)
def rank(state,menu):
    bowls=state[1]
    return (sum(w in bowl for w,bowl in zip(menu['wishes'],bowls)),sum(min(2,len([d for d in bowl if d!='空'])) for bowl in bowls))
def pick(state,menu,t):
    def value(candidate):
        _,after=candidate
        present=rank(after,menu)
        future=max(rank(following,menu) for _,following in transitions(after,menu,t+1)) if t<8 else present
        return future,present
    return max(transitions(state,menu,t),key=value)
def ledger(state):
    return '　'.join(f"{who}〔{''.join(bowl)}〕" for who,bowl in zip('外婆 阿岑 小禾 舅舅 阿满 阿桥'.split(),state[1]))
record={}
for name in ('river','ferry'):
    menu=json.loads((P/'recipes'/f'{name}.json').read_text())
    state=([[c,item] for c,item in zip('ABCDEF',menu['initial'])],[[] for _ in range(6)])
    moves=[]
    for t in range(9):
        move,state=pick(state,menu,t);moves.append(move)
    commands=[f'{i} {r}\n' for i,r in moves]
    with tempfile.TemporaryDirectory() as tmp:
        saved=Path(tmp)/'s.json'
        first=run(['play',name,'--save',saved],'m\n1 9\n'+''.join(commands[:4])+'q\n')
        assert len(json.loads(saved.read_text())['moves'])==4 and '本回尚未落筷' in first.stdout
        resume=run(['play',name,'--after',saved,'--save',saved],''.join(commands[4:]))
        replay=run(['replay',name,saved])
        assert ledger(state) in resume.stdout and ledger(state) in replay.stdout
        other='river' if name=='ferry' else 'ferry'
        cross=run(['replay',other,saved]);assert cross.returncode==2
        record[name]={'moves':moves,'independent_ledger':ledger(state),'terminal_grade':resume.stdout.strip().split('碗底账')[-1],'invalid_cross_menu_exit':cross.returncode,'raw_entry':first.stdout,'raw_resume':resume.stdout,'raw_replay':replay.stdout}
with fitz.open(P/'print'/'supper-a4.pdf') as doc:
    record['pdf_mm']=[[round(p.rect.width*25.4/72,2), round(p.rect.height*25.4/72,2)] for p in doc]
    record['paper_probe']=[span['text'] for p in doc for block in p.get_text('dict')['blocks'] if 'lines' in block for line in block['lines'] for span in line['spans'] if '60' in span['text'] or '50 mm' in span['text']]
print(json.dumps(record,indent=2,ensure_ascii=False))
