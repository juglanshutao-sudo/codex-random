"""Printed-card transcription; exercise full adjacency tree and actual CLI handoff."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path.cwd()))
from game import evaluate, winning_paths
from roster import BILLS

# Read from PDF page 2: bell 0, reed 1, drum 2. Difference 1 (mod 3) wins.
cards=dict(A=(0,1),B=(1,2),C=(2,0),D=(0,2),E=(1,0),F=(2,1),G=(0,1),H=(2,0))
season=[('ABCDE','A',''),('ABCDE','B',''),('ABCDE','D',''),('HABFD','A',''),
        ('ABCDEFGH','A','BE'),('BCDEFGHA','B','DG'),('EDHGABCF','G','AF'),('ABCDEFGH','C','FH')]
def trees(order):
    # Each node is (current singer, voice, subtree), carrying subtree structure to distinguish schedule vs tree.
    def walk(line,actions):
        if len(line)==1:
            yield line[0][0],line[0][2],actions
            return
        for i,((a,v,ta),(b,w,tb)) in enumerate(zip(line,line[1:])):
            winner=a if (v-w)%3 in (0,1) else b
            node=(winner,cards[winner][1],(ta,tb))
            yield from walk(line[:i]+[node]+line[i+2:],actions+(a+b,))
    yield from walk([(n,cards[n][0],n) for n in order],())

def cli(*args,stdin=None):
    return subprocess.run([sys.executable,'-B','game.py',*map(str,args)],input=stdin,text=True,capture_output=True)
def main():
    total=0
    for idx,(order,solo,duet) in enumerate(season,1):
        bill=f'{idx:02d}'; wins=set(); shapes=set(); ok_shapes=set(); bad=None
        for winner,tree,moves in trees(order):
            met=not duet or any(set(pair)==set(duet) for pair in moves)
            good=winner==solo and met
            actual=evaluate(order,solo,duet or None,moves)
            assert actual['result']==('win' if good else 'loss') and actual['board'][0][0]==winner and actual['duet_met']==met
            total+=1;shapes.add(tree)
            if good:wins.add(moves);ok_shapes.add(tree)
            if idx==8 and winner==solo and not met:bad=moves
        assert set(winning_paths(BILLS[bill]))==wins
        print(bill,'winning moves',len(wins),'winning/all trees',len(ok_shapes),len(shapes))
        if idx==8:
            good=min(wins)
            with TemporaryDirectory() as tmp:
                p=Path(tmp)/'rehearsal.json'
                x=cli('play','08',stdin=f'AH\n{good[0]}\nhint\nundo\n{good[0]}\n{good[1]}\nsave {p}\nquit\n')
                assert x.returncode==0 and '不是当前' in x.stdout and '可尝试' in x.stdout
                data=json.loads(p.read_text());assert data['moves']==list(good[:2])
                x=cli('replay',p,'--continue-play',stdin='\n'.join(good[2:])+f'\nsave {p}\nquit\n')
                assert x.returncode==0 and '谢幕成功' in x.stdout
                x=cli('replay',p);assert x.returncode==0 and '谢幕成功' in x.stdout
                y=cli('check','08',*bad);assert y.returncode==0 and '节目单未达成' in y.stdout and '未完成' in y.stdout and 'C·铃' in y.stdout
                print('saved/resumed win',good,'same-solo missed duet',bad)
                data['moves']=['AH']; p.write_text(json.dumps(data))
                assert cli('replay',p).returncode==2
    print('all independent schedule/winner/duet checks',total)
if __name__=='__main__':main()
