"""Exhaustive graph and physical-paper controls. Emit evidence from the PDFs."""
from pathlib import Path
import itertools
import sys
import json
import re
import pymupdf
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from play import SCENES, ROLES, WITNESS

def routes(scenes):
    edges={}
    found=set()
    paths=[]
    def visit(key,chain):
        assert key not in chain, "cycle"
        found.add(key)
        sc=scenes[key]
        if not sc['choices']:
            assert sc['paragraphs'][-1].endswith('堤脚广播站，收播。')
            paths.append(chain+[key])
            return
        assert len(sc['choices'])==2
        for _,word,target in sc['choices']:
            assert target in scenes, "missing receiver"
            assert scenes[target]['role']!=sc['role']
            visit(target,chain+[key])
    for k,sc in scenes.items():
        for _,word,target in sc['choices']:
            assert word not in edges, "duplicate cue"
            edges[word]=target
    for key,sc in scenes.items():
        for p in [*sc['paragraphs'], *WITNESS.get(key,())]:
            for sentence in re.split('[。？！]',p):
                assert not any(sentence.endswith(c) for c in edges),("false cue",sentence)
    visit('on',[])
    assert found==set(scenes)
    assert all(len(p)==5 and len({scenes[k]['role'] for k in p})==3 for p in paths)
    return paths

def extract():
    leaves={}
    for role in ROLES:
        with pymupdf.open(ROOT/'books'/f'{role}.pdf') as d:
            cover = re.sub(r'\s+','',d[0].get_text())
            for i,pg in enumerate(d):
                for x0,y0,x1,y1,*_ in pg.get_text('blocks'):
                    assert 19 < x0 < x1 < pg.rect.width-19 and 15 < y0 < y1 < pg.rect.height-10,(role,i,x0,y0,x1,y1)
                text=pg.get_text()
                m=re.search(r'接入　·　(.+?)\n([^\n]+)\n',text)
                if not m: continue
                keys=m[1].split('／')
                assert ''.join(keys)+f'{i+1:02d}' in cover or (i==1 and role=='editor' and '三人就位后，由你开场02' in cover)
                for cue in keys:
                    assert cue not in leaves
                    leaves[cue]=(role,i+1,m[2],text)
            n=len(d)
            with pymupdf.open(ROOT/'books'/f'{role}-fold.pdf') as spreads:
                assert len(spreads)==n//2
                for index,page in enumerate(spreads):
                    sheet=index//2
                    expected=(n-2*sheet,2*sheet+1) if index%2==0 else (2*sheet+2,n-2*sheet-1)
                    assert abs(page.rect.width-841.89)<1 and abs(page.rect.height-595.28)<1
                    for side,num in enumerate(expected):
                        rect=page.rect
                        if side==0: rect.x1/=2
                        else: rect.x0=rect.x1/2
                        half=page.get_text(clip=rect)
                        assert re.sub(r'\s+','',d[num-1].get_text()) == re.sub(r'\s+','',half),(role,index,side,num)
    return leaves

def tabletop(leaves,bits):
    cue='三人就位'
    records=[]
    for i in range(5):
        role,page,title,text=leaves[cue]
        entry=dict(heard=cue,role=role,page=page,title=title)
        if i>=3:
            # Match the printed directions against the opening word heard on this route.
            opening = records[1]['heard']
            mark = re.search(r'〔搪瓷碗〕(.*?)〔桃核〕(.*?)(?:任选一句念出|两路同读)', text.replace('\n',''))
            assert mark, text
            entry['witness'] = mark[1 if opening=='搪瓷碗' else 2]
            entry['object'] = opening
        if i<4:
            options=text.split('把声音交出去\n')[1].split(f'\n{page:02d}\n')[0]
            # Complete printed choices can wrap over lines. Each ends in a unique registered tail.
            flat=options.replace('\n','')
            pat='('+'|'.join(re.escape(c) for c in leaves if c!='三人就位')+')。'
            words=list(re.finditer(pat,flat))
            assert len(words)==2
            chosen=bits[i]
            hit=words[chosen]
            entry['spoken']=flat[0 if chosen==0 else words[0].end():hit.end()]
            cue=hit[1]
        else:
            assert '堤脚广播站，收播。' in text.replace('\n','')
            entry['spoken']='堤脚广播站，收播。'
        records.append(entry)
    return records
if __name__=='__main__':
    from copy import deepcopy
    paths=routes(SCENES)
    for failure in ('missing receiver','duplicate cue'):
        broken=deepcopy(SCENES)
        a,b=broken['on']['choices']
        broken['on']['choices']=(a,(b[0],a[1] if failure=='duplicate cue' else b[1],'absent' if failure=='missing receiver' else b[2]))
        try: routes(broken)
        except AssertionError as e: assert str(e)==failure
        else: raise AssertionError('corrupt script accepted')
    leaves=extract()
    trials={''.join(map(str,t)):tabletop(leaves,t) for t in itertools.product(range(2),repeat=4)}
    for p,trial in zip(paths,trials.values()):
        assert [SCENES[k]['title'] for k in p]==[r['title'] for r in trial]
        assert all(r['witness']==WITNESS[k][int(trial[1]['heard']=='桃核')] for k,r in zip(p[3:],trial[3:]))
    for left,right in [('0000','1000'),('0010','1010')]:
        assert trials[left][-1]['heard']==trials[right][-1]['heard']
        assert trials[left][-1]['witness']!=trials[right][-1]['witness']
    print(json.dumps(dict(route_count=len(paths),sheet_check='all imposed sides match exact logical pages',negative_controls=['missing receiver','duplicate cue'],table_reads={k:trials[k] for k in ('0000','1000','0010','1010')}),ensure_ascii=False,indent=2))
