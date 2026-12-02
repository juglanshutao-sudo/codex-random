"""Read the worksheet's physical cell positions independently of data attributes."""
from xml.etree import ElementTree as ET
from itertools import groupby

NS='{http://www.w3.org/2000/svg}'
def check_worksheet(path,s,d):
    tree=ET.parse(path)
    def cells(part):
        group=tree.find(f'{NS}g[@id="{part}"]')
        raw=[(int(r.get('x')),int(r.get('y')),r.get('fill')) for r in group]
        xs=sorted({x for x,y,c in raw})
        ys=sorted({y for x,y,c in raw},reverse=True)
        assert len(xs)*len(ys)==len(raw)
        return {(xs.index(x)+1,ys.index(y)+1):c for x,y,c in raw}
    threads=cells('threading')
    indices={r['end'] for r in d['repairs']}
    for i,shaft in enumerate(d['threading'],1):
        for j in range(1,5):
            fill='#f6f1e4' if shaft!=j else ('#b24e24' if i in indices else '#234c49')
            assert threads[i,j]==fill
    ties=cells('tieup')
    steps=cells('treadling')
    colors=cells('crossings')
    for t,lifts in enumerate(s['tieup'],1):
        for j in range(1,5):
            assert (ties[t,j]=='#234c49')==(j in lifts)
    for p,t in enumerate(s['treadling'],1):
        for j in range(1,5):
            assert (steps[j,p]=='#234c49')==(t==j)
        for i,shaft in enumerate(d['threading'],1):
            assert colors[i,p]==(s['warp'] if shaft in s['tieup'][t-1] else s['weft'])
    words=[t.text for t in tree.findall(NS+'text')]
    # Derive witnesses by finding maximal runs on three tiled copies.
    expected={}
    for axis,lines in [('weft',d['drawdown']),('warp',list(zip(*d['drawdown'])))]:
        for no,line in enumerate(lines,1):
            bits=list(line)
            period=len(bits)
            runs=[]
            if len(set(bits))==1:
                runs=[(bits[0],1,None)]
            else:
                pos=0
                for value,g in groupby(bits*3):
                    length=len(list(g))
                    if period<=pos<2*period and pos+length>2*period:
                        runs.append((value,pos-period+1,length))
                    pos+=length
            for bit,start,length in runs:
                face='Front' if bit==(axis=='warp') else 'Back'
                key=(axis,face,length is None)
                if key in expected and (expected[key][0] or 0)>=(length or 0):continue
                along,idx=('picks','end') if axis=='warp' else ('ends','pick')
                if length is None:
                    desc=f'all {period} {along}; continues through every repeat (unbounded)'
                else:
                    desc=f'{along} {start}–{period}  |  1–{(start+length-2)%period+1} next repeat ({length} crossings)'
                expected[key]=(length,f'{face} {axis}  /  {idx} {no}  /  {desc}')
    got=[line for line in words if line.startswith(('Front warp ','Front weft ','Back warp ','Back weft '))]
    assert sorted(got)==sorted(msg for length,msg in expected.values())
    return len(threads)+len(ties)+len(steps)+len(colors),len(got)
