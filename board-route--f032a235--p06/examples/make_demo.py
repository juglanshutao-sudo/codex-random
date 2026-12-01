"""Create a deterministic fictional communication board set with original symbols."""
import io
import json
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path(__file__).resolve().parent
COLORS = {'food':'#e3efe5','play':'#f5e4bd','yes':'#ecf0e2','no':'#efe0da',
          'rest':'#e3e9f5','cup':'#e2ecf3','apple':'#f5e2d5','home':'#e3efe5'}

def symbol(name):
    im = Image.new('RGBA', (200,150))
    d = ImageDraw.Draw(im)
    ink = '#214640'
    if name == 'food':
        d.pieslice((37,53,163,117),0,180,fill='#75a78b',outline=ink,width=5)
        d.line((34,68,166,68),fill=ink,width=6)
        for x in [70,94,118]: d.arc((x,28,x+18,57),70,265,fill=ink,width=4)
    elif name == 'play':
        d.ellipse((61,30,139,108),fill='#d49b48',outline=ink,width=5)
        d.arc((39,21,112,119),275,80,fill=ink,width=4)
        d.arc((89,16,168,114),105,245,fill=ink,width=4)
    elif name == 'yes':
        d.line([(54,74),(85,101),(145,43)],fill=ink,width=12)
    elif name == 'no':
        d.line((68,40,132,104),fill=ink,width=12); d.line((132,40,68,104),fill=ink,width=12)
    elif name == 'rest':
        d.rounded_rectangle((46,72,154,108),10,fill='#839ab2',outline=ink,width=5)
        d.line((44,44,44,115),fill=ink,width=6)
        d.ellipse((53,53,76,76),fill='#e4ba84',outline=ink,width=4)
    elif name == 'cup':
        d.polygon([(63,38),(138,38),(126,112),(75,112)],fill='#9fc6d4',outline=ink,width=5)
        d.line((70,64,130,64),fill=ink,width=4)
    elif name == 'apple':
        d.ellipse((61,45,139,111),fill='#d18e70',outline=ink,width=5)
        d.line((99,48,107,25),fill=ink,width=5)
    elif name == 'home':
        d.polygon([(49,70),(99,30),(151,70),(137,70),(137,110),(63,110),(63,70)],fill='#91b198',outline=ink,width=5)
    out=io.BytesIO(); im.save(out,format='PNG'); return out.getvalue()

def button(key,label,icon=None,target=None,**kw):
    obj={'id':key,'label':label,**kw}
    if icon: obj.update(image_id=icon,background_color=COLORS[icon])
    if target: obj['load_board']={'id':target}
    return obj

def board(key,name,order,buttons):
    return {'format':'open-board-0.1','id':key,'name':name,'locale':'zh-CN',
            'grid':{'rows':len(order),'columns':len(order[0]),'order':order},
            'images':[{'id':i,'path':f'images/{i}.png'} for i in COLORS]+[{'id':'remote','url':'https://example.invalid/symbol.png'}],
            'buttons':buttons}

boards=[
 board('start','日常沟通',[['food','play',None],['yes','no','rest']],[
      button('rest','休息','rest'),button('food','饮食','food','food'),button('yes','好','yes'),button('no','不要','no'),button('play','活动','play','play')]),
 board('food','饮食',[['drink','apple','home'],['more','cup',None]],[
      button('drink','饮品','cup','drinks'),button('apple','苹果','apple'),button('home','首页','home','start'),
      button('more','再来一些',image_id='remote'),button('cup','水','cup',vocalization='请给我水')]),
 board('play','活动',[['drink','rest','home'],['bad','hide','unknown']],[
      button('drink','喝点东西','cup','drinks'),button('rest','休息','rest'),button('home','首页','home','start'),
      button('bad','公园',target='park'),button('hide','私人',hidden=True),button('unknown','','yes')]),
 board('drinks','饮品',[['home',None],[None,'water']],[
      button('home','首页','home','start'),button('water','水','cup',vocalization='我想喝水')]),
 board('unused','旧板',[['x']],[button('x','旧词')])]
paths={b['id']:'boards/'+b['id']+'.obf' for b in boards}
files={'manifest.json':{'format':'open-board-0.1','root':paths['start'],'paths':{'boards':paths}}}
files.update({paths[b['id']]:b for b in boards})
with zipfile.ZipFile(BASE/'daybook.obz','w') as z:
    for path,obj in files.items():
        z.writestr(zipfile.ZipInfo(path),json.dumps(obj,ensure_ascii=False).encode(),zipfile.ZIP_DEFLATED)
    for name in COLORS:
        z.writestr(zipfile.ZipInfo('images/'+name+'.png'),symbol(name),zipfile.ZIP_DEFLATED)
