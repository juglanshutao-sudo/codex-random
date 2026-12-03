"""Generate the self-contained reader and vector A4 cut sheets."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
from art import *

ROOT=Path(__file__).resolve().parent
NAMES=['车窗封面','站檐','拱门','三个人','街沿','最后一面墙']
def page(n,head,sub,content):
    d=(txt(11,14,2.9,'纸上剧场  /  LAST SERVICE')+txt(199,14,2.9,f'剪装手册     {n} / 7',anchor='end')+
       line(11,18,199,18,'#56706a')+txt(11,32,7.4,head,font='Noto Serif CJK SC,serif')+txt(11,40,3.1,sub)+content+
       line(11,282,199,282,'#929683')+txt(11,289,2.7,'末班车从书里开过    /    NIGHT EDITION')+txt(199,289,2.7,'A4  ·  原大 100%',anchor='end'))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'+d+'</svg>'
def para(x,y,lines,step=5.5,size=3.25):
    return ''.join(txt(x,y+k*step,size,t) for k,t in enumerate(lines))
def guide():
    c=rect(12,48,186,35,'#173234')+txt(18,59,5,'一个站台，三场分别。',GOLD,font='Noto Serif CJK SC,serif')
    c+=txt(18,68,3.5,'从封面的 ○、◇ 或 △ 看进去。每扇窗都通向同一条轨道，','#f4e8c8')+txt(18,75,3.5,'只有远墙上的那句话，属于你正对着的人。','#f4e8c8')
    c+=txt(12,95,4.8,'01　校尺与裁切')+para(12,103,['A4 单面原大打印，关闭“适合页面”。下面的横线应量得 50 mm。','建议景片用 160–200 g/m² 哑光纸，侧褶可用 100–140 g/m²。备直尺、裁切垫、笔刀、胶。'])
    c+=line(14,120,64,120,'#173234',.4)+line(14,118,14,122,'#173234')+line(64,118,64,122,'#173234')+txt(69,121,3,'50 mm')
    c+=txt(12,134,4.8,'02　留下有色部分')+para(12,142,['先在有 × 的白区内部起刀，沿边界剪空，再连两侧耳片一起裁下外轮廓。','景片两端的竖虚线只压痕。按 1 至 6 排列，各张图面朝向窥视者。'])
    c+=txt(12,163,4.8,'03　先用第 5 页的俯视定位图干装')+para(12,171,['两条侧褶印字向外。沿竖虚线交替折，V 朝内凹，M 朝外凸。把左右条分别立在图两侧。','六个外凸点对准 0、8、16、24、32、40 mm 线。每个折面斜长 5 mm，侧向内收 3 mm。','两侧各条的 1 端朝封面。耳片向后折、贴在紧接的侧褶内壁。第 6 张耳片改向前贴。胶只涂在耳片上。','等距确认后，在左右上缘各跨一条限长带。两端 6 mm 粘脚贴封面、末页外侧上沿。'])
    c+=txt(12,205,4.8,'04　展开阅读')+para(12,213,['轻轻拉直顶带。遮住另外两扇窗，一只眼正对当前窗口，约离窗 42 mm。','从左到右换孔。在每个窗沿缓慢左右移动约 3 mm，近处的肩膀会掠过更远的城墙。','若读不到句子，用定位图检查间距和前后顺序，再微调眼位。收起时将顶带中折向上。'])
    c+=txt(15,273,3.5,'第 6 页　工序放大图　　　　　　　第 7 页　原大三卡校准试片')
    c+=rect(12,239,186,26,'#eee7d4')+txt(16,249,3.8,'剪装册内页')+txt(16,257,3.05,'第 2–4 页　六张景片，每张 180 × 88 mm　　　　第 5 页　左右侧褶、限长带与定位图')
    return page(1,'末班车从书里开过','六景三孔剪刻隧道书   /   装配与阅读',c)
def sheet(i):
    a=''
    for j,dy in [(i,57),(i+1,170)]:
        a+=txt(15,dy-3,3.4,f'景 {j+1}   /   {NAMES[j]}　　距封面 {DEPTHS[j]} mm')
        a+=f'<g transform="translate(15 {dy})">'+plate(j,'print')+path(outline(j),'none','stroke="#273735" stroke-width=".19"')
        for sign in (-1,1):
            base=0 if sign==-1 else W
            pts=[(base,6),(base+sign*4,7.2),(base+sign*4,80.8),(base,82)]
            a+=path(polygon(pts),'#eee7d4','stroke="#173234" stroke-width=".2"')+line(base,6,base,82,'#ac352a',.48,'1.1 .7')
        a+=txt(-1.95,61,2.35,str(j+1),anchor='middle')
        for x in CENTRES if j<5 else []:a+=txt(x+7,34,3.5,'×','#9e9784','middle')
        a+='</g>'
    a+=txt(15,270,3.2,'× 白区剪空　　　有色外轮廓实线剪开　　　两边窄耳片沿虚线压折')
    return page(2+i//2,'站台景片　'+str(i+1)+' — '+str(i+2),'上边朝上 · 图面朝向眼睛 · 先剪内孔，后剪外边',a)
def binding():
    c=''
    for x,name in [(14,'左侧褶'),(78,'右侧褶')]:
        y=55;c+=txt(x,y-3,3.6,name+'  /  OUT')
        c+=rect(x,y,50,80,'#eee3cb')+path(polygon([(x,y),(x+50,y),(x+50,y+80),(x,y+80)]),'none','stroke="#173234" stroke-width=".25"')
        for k in range(1,10):
            v=k%2==1
            c+=line(x+k*5,y,x+k*5,y+80,'#854432',.24,'1 .8' if v else '2 .6 .4 .6')
            c+=txt(x+k*5,y+6,2.3,'V' if v else 'M',anchor='middle')
        for k in range(6):
            c+=txt(x+k*9.4+.9,y+74,2.1,str(k+1))
    for y in (63,89):
        x=143;c+=txt(x,y-3,3.25,'顶带　52 × 7 mm')+rect(x,y,52,7,'#e9dcbf')+path(polygon([(x,y),(x+52,y),(x+52,y+7),(x,y+7)]),'none','stroke="#173234" stroke-width=".2"')
        for u in (6,26,46):c+=line(x+u,y,x+u,y+7,'#854432',.25,'1 .7')
    c+=para(142,110,['每端粘脚 6 mm。','中间 40 mm 跨六景上缘。','中线折起便于合书。'],6)
    c+=txt(14,150,4.5,'俯视定位图　/　将景片底边立在相应横线上')+txt(14,157,3.2,'原大宽 180、深 40 mm。两侧锯齿朝书心收进。此图留在桌上，不粘入书中。')
    x,y=15,177
    for k in range(6):
        yy=y+8*k;c+=line(x,yy,x+180,yy,'#65726b',.25)+txt(105,yy-1,2.7,str(k+1)+'    /    '+NAMES[k],anchor='middle')
    for xx,dx in [(x,3),(x+180,-3)]:
        for k in range(5):
            yy=y+k*8;c+=line(xx,yy,xx+dx,yy+4,'#af4a31',.65)+line(xx+dx,yy+4,xx,yy+8,'#af4a31',.65)
    c+=txt(105,168,3.5,'眼睛从这里看 ↓',anchor='middle')+para(14,230,['侧褶共 10 个折面，每段平面宽 5 mm。先把奇数折线压成谷（V），偶数折线压成山（M）。','从两侧外面看，凹折位于相邻景片的中间，凸折处贴景片。纸条端点分别接第一张与末张。','避开前窗字样，将两条顶带各贴在离左右边约 8 mm 的位置。纸厚与用胶可能改变景深。'],6)
    return page(5,'书脊与限长带','实线裁切 · 虚线压折 · 左右侧褶印字面都朝外',c)
def workshop():
    c=''
    def block(y,title,description,diagram):
        return (rect(12,y,186,64,'#f4eddb')+txt(17,y+10,5,title)+
                para(102,y+23,description,8,3.8)+diagram)
    cut=rect(22,72,54,35,'#173234')+rect(29,78,39,21,'#fffaf0')
    cut+=path('M76 75 l9 2 v24 l-9 3z','#d9c095','stroke="#253c38" stroke-width=".6"')
    cut+=line(76,75,76,104,'#ad583e',.75,'2 1.4')+txt(49,92,7,'×','#9a624d','middle')
    c+=block(48,'1　先挖白区，留下耳片',['从 × 处进入白区。','沿窗与白纸的交界剪一圈。','浅色粘耳随外轮廓保留。','虚线用钝尖压出折痕。'],cut)
    fold=''
    for k in range(3):
        x=22+k*20
        fold+=line(x,155,x+10,143,'#864934',1.2)+line(x+10,143,x+20,155,'#864934',1.2)
        fold+=dot(x,155,1.4,'#173234')+line(x,155,x,137,'#173234',.7)
    fold+=txt(33,140,3.6,'V','#864934','middle')+txt(42,164,3.6,'M','#173234')
    c+=block(123,'2　看侧褶的端面',['纸条的印字面朝书外。','V 谷凹进书心，M 山顶向外。','每个 M 与一张景片的边平齐。','先照第 5 页的定位图干装。'],fold)
    ear=line(23,242,72,242,'#173234',2.5)+line(72,242,56,226,'#89654c',2.6)+line(56,226,72,210,'#89654c',2.6)
    ear+=line(72,242,61,231,'#dd784c',2.3)+txt(24,250,3.6,'景片','#173234')+txt(73,233,3.6,'胶在耳片','#864934')
    c+=block(198,'3　耳片贴在纸褶内壁',['每个耳片向后折。','只在 4 mm 宽的耳片抹胶。','第 6 张向前折，贴末个折面。','顶带两端粘脚各长 6 mm。'],ear)
    return page(6,'从剪孔到贴合','工序放大图　/　图中切口与折面放大示意，原大零件见第 2–5 页。',c)

def trial():
    # 1:1 excerpts of the right window. Unlike the book, each can stand on its own foot.
    c=''
    for i,(role,x) in enumerate(zip([0,3,5],[12,76,140])):
        label=['A　前窗','B　人形','C　字牌'][i]
        c+=txt(x,51,4.2,label)
        c+=f'<svg x="{x}" y="55" width="58" height="60" viewBox="117 12 58 60">'+plate(role,'test')+'</svg>'
        c+=rect(x,115,58,7,'#ead9ba')+path(polygon([(x,55),(x+58,55),(x+58,122),(x,122)]),'none','stroke="#173234" stroke-width=".27"')
        if i<2:c+=txt(x+35,76,4.2,'×','#8d7768','middle')+path(polygon(silhouette(146,role)),'none',f'transform="translate({x-117} 43)" stroke="#243534" stroke-width=".19"')
        c+=line(x,115,x+58,115,'#b0442d',.35,'1.5 1')+txt(x+29,120,2.8,'向后折脚　'+label[0],anchor='middle')
        c+=line(x+29,115,x+29,116.7,'#a04d35',.5)
    c+=txt(12,134,4.4,'在原大底图上立起三卡')+para(12,142,[
        '剪三张卡，A、B 挖白区，底脚向后折 90°。把折线中心短标对准图中的同名字母与黑点。',
        '按 A → B → C 向远处摆，画面朝眼睛。用可移胶固定底脚。让眼睛位于图上眼点正上方 29 mm。',
        '先从 A 看字，再把 B 整张右移到红三角，最后移回黑点。字牌左端应先受挡，复位后再出现。'],5.8)
    xx=49; base_y=221
    for label,depth in [('C',40),('B',24),('A',0)]:
        yy=base_y-depth
        c+=line(xx-29,yy,xx+29,yy,'#687a71',.45)+dot(xx,yy,.9,'#173234')
        c+=txt(xx-33,yy+1.2,3.5,label,anchor='end')+txt(xx+42,yy+1,3.25,f'{depth} mm')
        if label=='B':
            c+=path(polygon([(xx+8,yy),(xx+6.9,yy+2.4),(xx+9.1,yy+2.4)]),'#bd5638')+txt(xx+8,yy+6,2.9,'+8',anchor='middle')
    c+=line(xx,base_y+2,xx,base_y+40,'#8f8a79',.3,'1 1.3')+dot(xx,base_y+42,1.1,'#173234')+txt(xx+4,base_y+43,3.1,'眼点')
    c+=txt(114,181,4.2,'把现象带回书里')+para(114,192,['B 右移后，人物也向右。','若校准卡正常、书内缺字，','把第 4 张向反方向微移，','再用第 5 页检查六景间距。'],7,3.65)
    c+=txt(114,232,4.2,'对应数字版')+para(114,242,['选守灯窗，打开“试装校准”。','层距设 8 mm，眼位回 0，','把人形层从 0 移到 +8 mm。'],7,3.65)
    return page(7,'先试装一扇窗','校准试片　/　从守灯窗原大截取三张关键层，用废纸先试。正式书使用完整六层。',c)

def build():
    data=dict(centres=CENTRES,depths=DEPTHS,titles=TITLES,marks=MARKS,stories=STORIES,endings=ENDINGS,holes=[[silhouette(x,i) for x in CENTRES] for i in range(5)])
    defs=''.join(f'<g id="plate{i}">'+plate(i)+'</g>' for i in range(6))
    html=(ROOT/'viewer.html.in').read_text().replace('PLATES',defs).replace('=DATA;','='+json.dumps(data,ensure_ascii=False)+';')
    (ROOT/'index.html').write_text(html)
    pages=[guide()]+[sheet(i) for i in (0,2,4)]+[binding(),workshop(),trial()]
    html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0}section{width:210mm;height:297mm;break-after:page}svg{display:block}</style>'+''.join('<section>'+s+'</section>' for s in pages)
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-crashpad-for-testing','--no-zygote','--single-process','--disable-gpu','--disable-dev-shm-usage'])
        tab=b.new_page();tab.set_content(html);tab.evaluate('document.fonts.ready');tab.pdf(path=str(ROOT/'print-at-100.pdf'),prefer_css_page_size=True,print_background=True);b.close()
if __name__=='__main__': build()
