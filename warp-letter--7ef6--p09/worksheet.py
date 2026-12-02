"""Numbered working repeat and the periodic evidence behind its float report."""
from xml.etree import ElementTree as ET

NS='http://www.w3.org/2000/svg'

def sheet(s,d):
    ends=d['threading']
    picks=s['treadling']
    grid=d['drawdown']
    cell=22
    left,top=46,134
    cut=left+cell*len(ends)
    tie_left=cut+46
    cloth_top=top+4*cell+30
    bottom=cloth_top+len(picks)*cell
    width=max(770,tie_left+4*cell+40)
    seam=[f for f in d['floats'] if f['crosses_seam']]
    # At most one witness per face, direction and finite/unbounded class.
    samples={}
    for f in seam:
        key=(f['yarn'],f['face'],f['length'] is None)
        if key not in samples or (f['length'] or 0)>(samples[key]['length'] or 0):
            samples[key]=f
    height=bottom+115+max(1,len(samples))*24
    root=ET.Element(f'{{{NS}}}svg',dict(viewBox=f'0 0 {width} {height}',width=str(width),height=str(height),role='img'))
    def e(tag,parent=None,**kw):
        return ET.SubElement(root if parent is None else parent,f'{{{NS}}}{tag}',{k:str(v) for k,v in kw.items()})
    def label(x,y,txt,size=13,anchor='start',color='#233d36'):
        e('text',x=x,y=y,fill=color,**{'font-family':'DejaVu Sans, sans-serif','font-size':size,'text-anchor':anchor}).text=str(txt)
    def square(parent,x,y,color,**kw):
        e('rect',parent,x=x,y=y,width=cell,height=cell,fill=color,stroke='#c8c9bf',**{'stroke-width':0.5},**kw)
    e('title').text=s['phrase']+' — loom worksheet'
    e('desc').text='Numbered shafts, treadles and picks. Orange ends are parity bridges. The bottom table localizes seam floats.'
    e('rect',x=0,y=0,width=width,height=height,fill='#faf6eb')
    label(left,36,'Loom worksheet',26)
    label(left,64,'One repeat  /  first end at left, first pick at bottom  /  rising shed')
    label(left,90,'Threading  /  upper index = source letter ( + bridge )  /  lower index = loom end',12)
    threads=e('g',id='threading')
    bridges={r['end'] for r in d['repairs']}
    source=0
    for x,shaft in enumerate(ends):
        cx=left+x*cell
        bridge=x+1 in bridges
        source+=int(not bridge)
        label(cx+cell/2,top-20,'+' if bridge else source,10,'middle','#985024')
        label(cx+cell/2,top-6,x+1,10,'middle')
        for j in range(1,5):
            active=j==shaft
            color=('#b24e24' if x+1 in bridges else '#234c49') if active else '#f6f1e4'
            square(threads,cx,top+(4-j)*cell,color,**{'data-end':x+1,'data-shaft':j,'data-active':int(active)})
    for j in range(1,5):
        label(left-8,top+(4-j)*cell+15,j,11,'end')
    tie=e('g',id='tieup')
    label(tie_left,top-26,'Tie-up',13)
    for t,shafts in enumerate(s['tieup']):
        xx=tie_left+t*cell
        label(xx+cell/2,top-6,t+1,10,'middle')
        for j in range(1,5):
            active=j in shafts
            square(tie,xx,top+(4-j)*cell,'#234c49' if active else '#f6f1e4',**{'data-treadle':t+1,'data-shaft':j,'data-active':int(active)})
    cloth=e('g',id='crossings')
    tread=e('g',id='treadling')
    label(left,cloth_top-8,'Front face',12)
    label(tie_left,cloth_top-8,'Treadling',12)
    for p,(row,t) in enumerate(zip(grid,picks)):
        yy=bottom-(p+1)*cell
        label(left-8,yy+15,p+1,10,'end')
        for x,up in enumerate(row):
            square(cloth,left+x*cell,yy,s['warp'] if up else s['weft'],**{'data-end':x+1,'data-pick':p+1})
        for j in range(1,5):
            square(tread,tie_left+(j-1)*cell,yy,'#234c49' if j==t else '#f6f1e4',
                   **{'data-pick':p+1,'data-treadle':j,'data-active':int(j==t)})
    label(left,bottom+40,'Across the repeat seam',20)
    label(left,bottom+65,f'{len(seam)} crossing runs  /  longest example per yarn, face and binding class',13)
    if not samples:label(left,bottom+95,'Every finite run ends before crossing the repeat seam.')
    for i,f in enumerate(samples.values()):
        period=len(picks) if f['yarn']=='warp' else len(ends)
        line='end' if f['yarn']=='warp' else 'pick'
        along='picks' if line=='end' else 'ends'
        if f['length'] is None:
            detail=f'all {period} {along}; continues through every repeat (unbounded)'
        else:
            last=(f['start']+f['length']-2)%period+1
            detail=f'{along} {f["start"]}–{period}  |  1–{last} next repeat ({f["length"]} crossings)'
        label(left,bottom+94+i*24,f'{f["face"].title()} {f["yarn"]}  /  {line} {f["line"]}  /  {detail}')
    return ET.tostring(root,encoding='utf-8',xml_declaration=True)
