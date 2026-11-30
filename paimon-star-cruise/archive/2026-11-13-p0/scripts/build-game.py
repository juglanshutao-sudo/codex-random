#!/usr/bin/env python3
"""Build reproducible Lua + Beyond save v4; this is NOT an official GIL writer."""
import copy, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLATFORMS=['KEYBOARD','TOUCHSCREEN','CONTROLLER_CONSOLE','CONTROLLER_MOBILE']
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
      value.update(imageId=100001,imageSource='StaticReference',imageType=None,imageColor=0xff18263a,
        enableMask=False,enableSoftEdge=False,softEdgeMode='Percentage',softEdgeWidthX=8,softEdgeWidthY=8,
        horizontalSoftRange=85,verticalSoftRange=85,enableFill=False,fillType='Horizontal',fillHorizontalType='Left',
        fillVerticalType='Bottom',fillRadial90Type='BottomLeft',fillRadialType='Bottom',fillAmount=1,reverseMaskArea=False)
      value['giaRaw'].update(imageSlotType=0,imageField502=1,imageField504=1,imageField505=1,imageField507=2,imageFillType=1)
    if kind=='textbox':
      value.update(text='',fontSize=24,minimumFontSize=18,adaptiveFontSize=True,fontColor=0xffedf4fa,
        bgColor=0,enableOutline=False,outlineColor=0,horizontalAlignment='Middle',verticalAlignment='Middle')
      value['giaRaw'].update(textField501=20,textField503=12,textAlign=1)
    if kind=='cursor':value.update(raycastTarget=True);value['giaRaw']['cursorField501']=1
    value.update(extra)
    return value

def main():
    global seq
    seq=0
    source='-- Generated; edit src/game-core.lua and src/client-ui.lua.\n'+(ROOT/'src/game-core.lua').read_text(encoding='utf-8')+'\n'+(ROOT/'src/client-ui.lua').read_text(encoding='utf-8')
    container=node('server-container','ElementFlightUI',w=0,h=0)
    for t in container['transformByPlatform'].values():t['anchorMin']={'x':0,'y':0};t['anchorMax']={'x':1,'y':1}
    root=node('container','GameRoot',w=1600,h=900)
    root['scriptMappingIds']=[1073760001]
    children=[]
    def add(kind,name,x=0,y=0,w=80,h=40,**extra):
        result=node(kind,name,x,y,w,h,**extra);children.append(result);return result
    add('image','Background',w=1600,h=900,imageColor=0xff091320)
    add('image','FieldBorder',w=650,h=610,imageColor=0xff315068)
    add('image','Field',w=640,h=600,imageColor=0xff101f31)
    for x in [-160,0,160]:add('image','Lane'+str(x),x=x,w=1,h=600,imageColor=0xff26384c)
    for y in [-200,-100,0,100,200]:add('image','Grid'+str(y),y=y,w=640,h=1,imageColor=0xff192c40)
    for i in range(12):
        add('image',f'Aura{i+1}',w=57,h=57,imageId=100006,imageColor=0xff5adafa,visible=False)
        add('image',f'Enemy{i+1}',w=36,h=36,imageId=100001,imageColor=0xffff6978,visible=False)
    for i in range(32):add('image',f'Bullet{i+1}',w=7,h=20,imageColor=0xffff7e4a,visible=False)
    add('image','Flame',y=-261,w=12,h=26,imageId=100003,imageColor=0xffff7e4a)
    add('image','Player',y=-235,w=35,h=42,imageId=100003,imageColor=0xffedf4fa)
    add('textbox','Eyebrow',x=-540,y=325,w=320,h=36,text='P0 / ELEMENT FLIGHT',fontSize=18,fontColor=0xff69ccd8)
    add('textbox','Title',x=-540,y=260,w=320,h=105,text='元素回路\n雷霆试航',fontSize=40)
    add('textbox','Mission',x=-540,y=90,w=310,h=165,text='拦截全部 12 架敌机\n\n红色：侦察机\n紫色：装甲机\n\n交替火 / 冰命中触发融化',fontSize=22,fontColor=0xffa9bed1)
    add('textbox','Element',x=-540,y=-80,w=310,h=48,text='火焰弹 / PYRO',fontSize=26)
    add('textbox','Controls',x=540,y=195,w=310,h=250,text='W A S D  移动\n按住普通攻击键  射击\n\n1  出击 / 切换元素\n2  暂停 / 继续\n3  重开本局',fontSize=23,fontColor=0xffb5c7d7)
    add('textbox','Notice',x=540,y=-90,w=310,h=170,text='火 + 冰 → 融化\n额外 4 点伤害并移除护甲\n\n装甲耗尽或敌机漏网\n本次拦截失败',fontSize=22,fontColor=0xff9fb5c8)
    add('textbox','Hud',y=350,w=650,h=50,fontSize=26)
    add('textbox','Reaction',y=-340,w=650,h=45,fontSize=24)
    add('textbox','StateLabel',y=-405,w=760,h=28,fontSize=16,fontColor=0xff8299ad)
    for name,label,x,y,w in [('Start','1  出击',-540,-220,270),('Pause','2  暂停',540,-250,260),('Restart','3  重开',540,-330,260),('Fire','射击',-540,-320,270)]:
        add('image',name+'Back',x=x,y=y,w=w,h=60,imageColor=0xff243d54)
        add('textbox',name+'Label',x=x,y=y,w=w,h=60,text=label,fontSize=24)
        add('cursor',name+'Button',x=x,y=y,w=w,h=60)
    for name,label,x,y in [('Left','←',-270,-340),('Right','→',270,-340),('Up','↑',-270,-405),('Down','↓',270,-405)]:
        add('textbox',name+'Label',x=x,y=y,w=50,h=42,text=label,fontSize=25)
        add('cursor',name+'Button',x=x,y=y,w=50,h=42)
    add('textbox','Overlay',w=600,h=250,text='元素回路\n按 1 开始',fontSize=36,bgColor=0xe8101f31)
    # Authoring list order: first sibling renders in front.
    root['children']=list(reversed(children));container['children']=[root]
    clientRoot=node('container','UnusedTemplateRoot',w=1600,h=900)
    save={'format':'qxqy-simulator-save','version':4,'meta':{'name':'元素回路：雷霆试航 P0'},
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
