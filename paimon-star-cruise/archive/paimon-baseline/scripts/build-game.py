#!/usr/bin/env python3
"""Build reproducible Lua + Beyond save v4; this is NOT an official GIL writer."""
import copy, hashlib, json
from pathlib import Path
from paimon_ui import paimon
ROOT=Path(__file__).resolve().parents[1]
PLATFORMS=['KEYBOARD','TOUCHSCREEN','CONTROLLER_CONSOLE','CONTROLLER_MOBILE']
IMAGE_SELECTION=json.loads((ROOT/'config/native-images.json').read_text(encoding='utf-8'))
seq=0

def node(kind,name,x=0,y=0,w=80,h=40,**extra):
    global seq
    seq+=1
    transform={'scale':{'x':1,'y':1,'z':1},'rotation':{'x':0,'y':0,'z':0},
      'anchorMin':{'x':0.5,'y':0.5},'anchorMax':{'x':0.5,'y':0.5},
      'offset':{'x':x,'y':y},'size':{'x':w,'y':h},'pivot':{'x':0.5,'y':0.5}}
    value={'id':'ev'+str(seq),'guid':1073750000+seq,'kind':kind,'name':name,
      'active':True,'visible':True,'canControllerFocus':False,'syncAllDevices':True,
      'giaRelatedGuids':[],'giaRaw':{'genericField501':0,'footerField505':0},
      'transformByPlatform':{p:copy.deepcopy(transform) for p in PLATFORMS},
      'children':[],'scriptMappingIds':[]}
    if kind=='container':value.update(showCursor=True,isolateNavigation=False,disableKeyEventPassthrough=True,disableCursorEventPassthrough=True)
    if kind=='image':
      value.update(imageId=100001,imageSource='StaticReference',imageType='Basic',imageColor=0xff18263a,
        enableMask=False,enableSoftEdge=False,softEdgeMode='Percentage',softEdgeWidthX=8,softEdgeWidthY=8,
        horizontalSoftRange=85,verticalSoftRange=85,enableFill=False,fillType='Horizontal',fillHorizontalType='Left',
        fillVerticalType='Bottom',fillRadial90Type='BottomLeft',fillRadialType='Bottom',fillAmount=1,reverseMaskArea=False)
      value['giaRaw'].update(imageSlotType=0,imageField502=1,imageField504=1,imageField505=1,imageField507=2,imageFillType=1)
    if kind=='textbox':
      value.update(text='',fontSize=24,minimumFontSize=12,adaptiveFontSize=False,fontColor=0xffedf4fa,
        bgColor=0,enableOutline=False,outlineColor=0,horizontalAlignment='Middle',verticalAlignment='Middle')
      value['giaRaw'].update(textField501=20,textField503=12,textAlign=1)
    if kind=='cursor':value.update(raycastTarget=True);value['giaRaw']['cursorField501']=1
    value.update(extra)
    if kind=='image' and str(value['imageId']) not in IMAGE_SELECTION['images']:
        raise ValueError(f'Unverified native image ID {value["imageId"]} on {name}; inspect catalog first')
    return value

def main():
    global seq
    seq=0
    source='-- Generated; edit src/combat.lua, src/game-core.lua and src/client-ui.lua.\n'+'\n'.join((ROOT/'src'/f).read_text(encoding='utf-8') for f in ['combat.lua','game-core.lua','client-ui.lua'])
    container=node('server-container','ElementFlightUI',w=0,h=0)
    for t in container['transformByPlatform'].values():t['anchorMin']={'x':0,'y':0};t['anchorMax']={'x':1,'y':1}
    root=node('container','GameRoot',w=1600,h=900)
    root['scriptMappingIds']=[1073760001]
    children=[]
    def add(kind,name,x=0,y=0,w=80,h=40,**extra):
        result=node(kind,name,x,y,w,h,**extra);children.append(result);return result
    cream=0xffece5d8;gold=0xffd5bd91;muted=0xffa5b0bf
    def art(name,id,x=0,y=0,w=48,h=48,color=0xffffffff,**kw):
        return add('image',name,x,y,w,h,imageId=id,imageColor=color,**kw)
    def label(name,text,x=0,y=0,w=280,h=48,size=24,color=cream,**kw):
        return add('textbox',name,x,y,w,h,text=text,fontSize=size,fontColor=color,**kw)
    add('image','Background',w=1600,h=900,imageColor=0xff172434)
    art('SkyGlow',106057,x=-200,y=80,w=1500,h=1000,color=0x283f8a96)
    art('SkyGlowRight',106057,x=650,y=-230,w=900,h=800,color=0x222c7299)
    for i in range(38):
        x=((i*197+71)%1510)-755;y=((i*113+29)%810)-405
        art('SkyStar'+str(i),100004,x,y,3 if i%4 else 5,3 if i%4 else 5,color=0x50b3c6d5)
    add('image','FieldBorder',w=652,h=612,imageColor=0xff8f846b)
    add('image','Field',w=648,h=608,imageColor=0xff0c1d2e)
    art('FieldGlow',106057,y=-70,w=630,h=600,color=0x30497b88)
    art('FieldEmblem',106033,y=20,w=460,h=460,color=0x168caeb9)
    # Native decorative corners. Basic sizing avoids guessing nine-slice metadata.
    art('FieldFrame',106051,w=650,h=610,color=0xffac9c7e,imageType='Stretch')
    for i in range(23):
        art('FieldStar'+str(i),100004,((i*131)%584)-292,((i*79)%540)-270,
            3+(i%3),3+(i%3),color=0x6594b4c2)
    # Header and quiet side panels use verified static images, not arbitrary URLs.
    art('TitleMark',103014,x=-716,y=371,w=48,h=48)
    label('Title','派蒙的星海巡航',x=-490,y=371,w=370,h=65,size=38)
    label('Eyebrow','元素试炼 · 初程',x=-545,y=318,w=310,size=20,color=gold)
    art('PortraitRing',100006,x=-540,y=150,w=220,h=220,color=0x30d5bd91)
    art('PortraitGlow',106057,x=-540,y=140,w=300,h=300,color=0x346daebc)
    children.append(paimon(node,'PaimonPortrait',-540,135,2))
    label('PaimonName','派 蒙',x=-540,y=-5,size=31)
    label('PaimonLine','「这次就看派蒙的吧！」',x=-540,y=-49,size=21,color=gold)
    art('ElementIcon',103009,x=-642,y=-121,w=43,h=43)
    label('Element','火元素攻击',x=-506,y=-121,w=215,size=25)
    label('PilotStats','Lv. 90    攻击力 1000\n暴击率 25%    暴击伤害 50%',x=-540,y=-188,h=72,size=19,color=muted)
    label('MoveHint','W A S D  移动\n按住普通攻击键发射元素弹',x=-540,y=-370,h=75,size=18,color=muted)
    label('GoalTitle','挑战目标',x=540,y=278,size=28,color=gold)
    label('Hud','击败敌人  00 / 12',x=540,y=228,w=320,size=26)
    label('GoalHint','拦截全部敌人，守住这片星海',x=540,y=183,w=330,size=18,color=muted)
    art('PyroSkill',103009,x=422,y=104,w=50,h=50)
    label('PyroSkillTitle','火元素',x=560,y=114,w=220,size=25)
    label('PyroSkillDetail','命中冰附着 → 融化 ×2',x=560,y=78,w=245,size=18,color=muted)
    art('CryoSkill',103010,x=422,y=5,w=50,h=50)
    label('CryoSkillTitle','冰元素',x=560,y=15,w=220,size=25)
    label('CryoSkillDetail','命中火附着 → 融化 ×1.5',x=560,y=-21,w=245,size=18,color=muted)
    label('SkillHint','按 1 切换元素\n连续命中时，元素附着有冷却',x=540,y=-104,w=335,h=72,size=19,color=muted)
    label('StageTitle','星海拦截',y=355,w=500,size=29,color=gold)
    label('Reaction','交替元素，触发融化',y=-336,w=420,h=34,size=19,color=muted)
    add('image','HealthTrack',y=-380,w=370,h=9,imageColor=0xff334048)
    add('image','HealthFill',y=-380,w=370,h=9,imageColor=0xff96d65c,enableFill=True)
    label('HealthText','3000 / 3000',y=-408,w=300,h=34,size=18)
    label('LevelLabel','Lv. 90',x=-239,y=-380,w=90,h=34,size=18,color=0xffcfdbb9)
    label('StateLabel','',y=-430,w=760,h=20,size=14,visible=False)
    for name,text,x,y,w,id in [('Start','1  开始挑战',-540,-280,290,100102),
        ('Pause','',710,371,55,101046),('Restart','',635,371,55,100126),
        ('Fire','',640,-297,90,102029)]:
        if name=='Start':
            art(name+'Back',106038,x,y,w,58,color=gold,imageType='Stretch')
            label(name+'Label',text,x,y,w,58,size=24)
        else:
            art(name+'Back',106030,x,y,w,w,color=0xffa99b83)
            art(name+'Icon',id,x,y,w*0.62,w*0.62,color=cream)
        add('cursor',name+'Button',x=x,y=y,w=w,h=58 if name=='Start' else w)
    label('PauseKey','2',x=710,y=328,w=40,h=32,size=18,color=muted)
    label('RestartKey','3',x=635,y=328,w=40,h=32,size=18,color=muted)
    label('FireHint','按住射击',x=640,y=-370,w=140,size=18,color=muted)
    for name,icon,x,y in [('Left',100104,413,-288),('Right',100103,513,-288),
        ('Up',100112,463,-238),('Down',100111,463,-338)]:
        art(name+'Back',106030,x,y,44,44,color=0xff6f7d88)
        art(name+'Icon',icon,x,y,24,24,color=cream)
        add('cursor',name+'Button',x=x,y=y,w=48,h=48)
    # Runtime combat layer.
    for i in range(12):
        art(f'Enemy{i+1}',102034,w=44,h=44,color=0xffead9c2,visible=False)
        art(f'Aura{i+1}',103009,w=23,h=23,visible=False)
        add('image',f'EnemyTrack{i+1}',w=52,h=4,imageColor=0xff503943,visible=False)
        add('image',f'EnemyHP{i+1}',w=52,h=4,imageColor=0xffe5776a,enableFill=True,visible=False)
    for i in range(32):
        art(f'Bullet{i+1}',100004,w=10,h=24,color=0xffff9b70,visible=False)
    art('PlayerGlow',106057,y=-235,w=100,h=100,color=0x405acdba)
    children.append(paimon(node,'Player',0,-235,0.72))
    art('Flame',103009,y=-270,w=20,h=20)
    for i in range(24):
        label(f'Damage{i+1}','',w=160,h=66,size=30,visible=False,
              enableOutline=True,outlineColor=0xb8282330,adaptiveFontSize=False)
        label(f'Melt{i+1}','融化',w=120,h=44,size=23,color=0xffffc07a,visible=False,
              enableOutline=True,outlineColor=0x90282330)
    art('OverlayBack',100001,w=570,h=190,color=0xf01b2939)
    art('OverlayFrame',106051,w=570,h=190,color=gold,imageType='Stretch')
    label('Overlay','派蒙，准备出发！\n点击「开始挑战」或按 1',w=540,h=175,size=28,color=cream)
    # Authoring list order: first sibling renders in front.
    root['children']=list(reversed(children));container['children']=[root]
    clientRoot=node('container','UnusedTemplateRoot',w=1600,h=900)
    save={'format':'qxqy-simulator-save','version':4,'meta':{'name':'派蒙的星海巡航 · 本地预览'},
      'activeAssetType':'server-control-template','assets':{},
      'serverLogic':{'version':1,'rules':[]},
      'controlGuidChanges':[],'scriptSync':None}
    for key,type_,root_ in [('server','server-control-template',container),('client','client-control-template',clientRoot)]:
        save['assets'][key]={'version':1,'layoutSchemaVersion':2,'meta':{'name':'ElementFlight','assetType':type_,'sourceFormat':'authoring','sourceFile':''},
          'canvasId':'pc-16-9','selectedId':root_['id'],'root':root_}
    save['assets']['scripts']=[{'id':'ev-main-script','guid':1073760001,'path':'element-flight.lua','source':source,
      'controlId':root['id'],'controlAsset':'server-control-template','params':{}}]
    (ROOT/'assets').mkdir(exist_ok=True);(ROOT/'exports').mkdir(exist_ok=True)
    (ROOT/'assets/project.save.json').write_text(json.dumps(save,ensure_ascii=False,indent=2)+'\n', encoding='utf-8')
    (ROOT/'exports/element-flight.lua').write_text(source, encoding='utf-8')
    print(json.dumps({'lua':'exports/element-flight.lua','project':'assets/project.save.json',
      'sha256':hashlib.sha256(source.encode()).hexdigest(),'controls':seq,'official_editor_verified':False},ensure_ascii=False))
if __name__=='__main__':main()
