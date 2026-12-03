from pathlib import Path
import re
import sys
import fitz
from PIL import Image
base=Path(sys.argv[1])
r=fitz.open(base/'postmark-lots.pdf')
s=fitz.open(base/'postmark-lots-route-slips.pdf')
b=fitz.open(base/'postmark-lots-A4-booklet.pdf')
card=s[0]
font=next(f for f in r[0].get_fonts() if f[4]=='body')
card.insert_font(fontname='reviewink',fontbuffer=r.extract_font(font[0])[-1])
def clicked(pg,word,destination,clip=None):
    page=r[pg-1]
    boxes=page.search_for(word,clip=clip)
    assert len(boxes)==1,(pg,word,boxes)
    ctr=(boxes[0].tl+boxes[0].br)/2
    got=[k['page']+1 for k in page.get_links() if ctr in k['from']]
    assert got==[destination],(pg,word,got,destination)
    return destination
def write(side,key,value):
    half=card.rect.width/2
    cut=fitz.Rect(side*half+6,220,(side+1)*half-6,548)
    a,=card.search_for(key,clip=cut)
    x,y=a.x0+49,a.y1-3
    if key in ('首封里，我读到','回信里，另一人记得'):
        x,y=a.x0,a.y1+23
    card.insert_text((x,y),value,fontsize=12,fontname='reviewink',color=(.1,.25,.48))
    assert value in card.get_textbox(fitz.Rect(x-1,y-16,x+170,y+4)),(key,value)
cases=[('丙',2,'裁衣埠','12','纽扣','棉衣','空格',7,18,14,'我隔着封摸见那粒扣子','后来只把它压在纸上揉了揉'),
       ('甲',3,'补网街','12','针眼','水缸','纸带',13,17,8,'按到第七个凸点才摸见旧门槛','我把门槛点得密些')]
for side,(q,die,street,gate,obj,stamp,wrong,a,z,t,l1,l2) in enumerate(cases):
    qbox=r[2].search_for('问'+q)[0]
    roll=r[2].search_for(str(die),clip=fitz.Rect(25,220,68,490))[0]
    inter=fitz.Rect(qbox.x0-44,roll.y0-5,qbox.x1+44,roll.y1+4)
    assert street+gate in ''.join(r[2].get_textbox(inter).split())
    clicked(3,street,4,inter)
    streetbox=r[3].search_for(street)[0]
    gatebox=r[3].search_for(gate+' 号')[0]
    sel=fitz.Rect(gatebox.x0-20,streetbox.y0-4,gatebox.x1+20,streetbox.y1+4)
    clicked(4,f'{a:02} 页',a,sel)
    assert obj in r[a-1].get_text()
    clicked(a,stamp,23,fitz.Rect(155,403,220,449))
    clicked(23,wrong,a)
    assert '若又回到首封' in r[a-1].get_text()
    assert '按 02 页存根翻回首封' in r[22].get_text()
    assert '核对物件和两个戳字' in r[22].get_text()
    clicked(a,stamp,23,fitz.Rect(155,403,220,449))
    clicked(23,stamp,z)
    clicked(z,f'{t:02} 页',t,fitz.Rect(85,450,239,480))
    clicked(t,'翻到 24 页',24,fitz.Rect(85,485,239,520))
    for k,v in [('问号',q),('点数',str(die)),('街名',street),('门牌',gate),('物件',obj),('戳字',stamp),('首封页',f'{a:02}'),('回信页',f'{z:02}'),('补读页',f'{t:02}'),('签收日','12/03'),('首封里，我读到',l1),('回信里，另一人记得',l2)]:
        write(side,k,v)
    print(q,die,street,gate,a,wrong,'=>',a,stamp,'=>',z,t,24)
pairs=[]
for pg in b:
    row=[]
    for x in (0,pg.rect.width/2):
        val=pg.get_textbox(fitz.Rect(x,0,x+pg.rect.width/2,pg.rect.height))
        row.append(int(re.findall(r'(\d{2})\s*/\s*24',val)[0]))
    pairs.append(row)
assert pairs==[[24,1],[2,23],[22,3],[4,21],[20,5],[6,19],[18,7],[8,17],[16,9],[10,15],[14,11],[12,13]]
print(pairs)
pm=card.get_pixmap(matrix=fitz.Matrix(1.2,1.2),alpha=False)
Image.frombytes('RGB',(pm.width,pm.height),pm.samples).save(sys.argv[2],quality=90)
