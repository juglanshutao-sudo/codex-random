"""Validate the annotated paper handoff, coaching pivot and continuation using printed game rules."""
from collections import defaultdict,Counter
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import fitz
sys.path[:0]=[str(Path.cwd()),str(Path(__file__).parent)]
from acceptance_check import trees,season
from game import diagnose
from roster import BILLS

def command(*args,stdin=None):
    return subprocess.run([sys.executable,'-B','game.py',*map(str,args)],text=True,capture_output=True,input=stdin)
def run():
    cases=0; level_count=Counter(); comparisons=0
    for n,(order,solo,duet) in enumerate(season,1):
        bid=f'{n:02}';stat=defaultdict(Counter);leaf=[]
        for who,structure,moves in trees(order):
            met=not duet or any(set(duet)==set(pair) for pair in moves)
            win=who==solo and met
            for i in range(len(moves)+1):
                stat[moves[:i]].update(total=1,solo=int(who==solo),duet=int(met),wins=int(win))
            leaf.append(moves)
        rng=random.Random(n+48122)
        probes={(),*rng.sample(leaf,min(12,len(leaf)))}; by_depth={}
        for moves in leaf:
            fail=next((idx for idx in range(1,len(moves)+1) if stat[moves[:idx]]['wins']==0),None)
            if fail is not None:by_depth.setdefault(fail,moves)
        for fail,m in by_depth.items():probes.update((m[:max(0,fail-1)],m[:fail],m))
        for moves in probes:
            fail=next((idx for idx in range(1,len(moves)+1) if stat[moves[:idx]]['wins']==0),None)
            prefix=moves[:fail-1] if fail else moves
            d=diagnose(BILLS[bid],list(moves))
            assert d['failed_turn']==fail and d['chosen']==(moves[fail-1] if fail else None) and tuple(d['prefix'])==prefix
            opts={k[-1]:v for k,v in stat.items() if len(k)==len(prefix)+1 and k[:-1]==prefix}
            assert d['options']==opts,(m,opts,d)
            comparisons+=len(opts);cases+=1;level_count[(fail or 0)]+=1
    print('tested prefixes/next-move tables',cases,comparisons,'pivot distribution',dict(sorted(level_count.items())))
    with TemporaryDirectory() as td:
        tmp=Path(td);paper=tmp/'paper.pdf'
        # Copy and write genuine blank sheet, independently of the author's sheet helper.
        with fitz.open('print/encore-line.pdf') as src:
            assert len(src)==6
            blank=fitz.open();blank.insert_pdf(src,from_page=3,to_page=3)
        page=blank[0]
        lost=('AB','DE','EF','GH','EG','CG','BC')
        page.insert_text((84,171),'08',fontsize=12)
        for i,pair in enumerate(lost):
            page.insert_text((93,367+43*i),pair,fontsize=12)
        blank.save(paper);blank.close()
        with fitz.open(paper) as saved:
            v=saved[0]
            read=[v.get_textbox(fitz.Rect(80,342+43*i,148,380+43*i)).strip() for i in range(7)]
            assert read==list(lost)
        source=tmp/'record.json';retry=tmp/'retry.json'
        created=command('check','08',*read,'--save',source)
        assert '节目单未达成' in created.stdout
        source_bytes=source.read_bytes()
        ans=command('coach',source,'--retry',retry)
        assert ans.returncode==0 and '第 2 拍' in ans.stdout and 'DE' in ans.stdout
        rec=json.loads(retry.read_bytes())
        assert rec=={'format':'encore-line/1','bill':'08','moves':['AB']}
        retry_bytes=retry.read_bytes()
        assert command('coach',source,'--retry',retry).returncode==2 and retry.read_bytes()==retry_bytes and source.read_bytes()==source_bytes
        finish=command('replay',retry,'--continue-play',stdin='EF\nFG\nFH\nDH\nCD\nBC\nquit\n')
        assert finish.returncode==0 and '谢幕成功' in finish.stdout
        print('7 paper moves recovered; first failure DE #2; retry preserved AB; successful continuation and no overwrite')
if __name__=='__main__':run()
