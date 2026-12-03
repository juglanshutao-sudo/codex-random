"""Vector artwork in A4 millimetres. Page layouts share one deal fingerprint."""
import hashlib
import os
from pathlib import Path
import tempfile
import zipfile
from xml.etree import ElementTree as ET
from game import NAMES

INK = "#173e41"
RED = "#963d28"
FONT = "Noto Sans CJK SC,Source Han Sans SC,Microsoft YaHei,sans-serif"
SERIF = "Noto Serif CJK SC,Songti SC,serif"
SYMBOLS = {
    "A":"M0 -8 v15 M-4 -4 H4 M-8 1 Q-7 6 0 8 Q7 6 8 1 M-8 1 l0 4 M8 1 l0 4",
    "B":"M-9 6 H9 M-8 5 V-5 M8 5 V-5 M-8 -4 Q0 5 8 -4 M-4 -1 V5 M0 1 V5 M4 -1 V5",
    "C":"M0 -8 V5 M-2 -6 L-8 3 H-2 Z M2 -5 L7 3 H2 Z M-8 6 H8 L5 8 H-5 Z",
    "D":"M-6 8 H6 M-4 7 L-2 -3 H2 L4 7 M-3 -4 V-7 H3 V-4 Z M-5 -3 H5 M-5 -8 L0 -11 L5 -8",
}


def el(parent, tag, **attrs):
    return ET.SubElement(parent,tag,{k.replace("_","-"):str(v) for k,v in attrs.items()})


def txt(root,x,y,what,size=3.2,**attrs):
    el(root,"text",x=x,y=y,font_size=size,**attrs).text=str(what)


def line(root,x1,y1,x2,y2,color=INK,weight=.28,**attrs):
    el(root,"line",x1=x1,y1=y1,x2=x2,y2=y2,stroke=color,stroke_width=weight,**attrs)


def stamp(root,x,y,mark,scale=.75):
    g = el(root,"g",transform=f"translate({x} {y}) scale({scale})",
           fill="none",stroke=INK,stroke_width=1.15,stroke_linejoin="round",
           stroke_linecap="round")
    el(g,"circle",cx=0,cy=0,r=12)
    el(g,"path",d=SYMBOLS[mark])


def sheet(deal,title,number,subtitle):
    root = ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"210mm","height":"297mm",
                            "viewBox":"0 0 210 297","font-family":FONT,"fill":INK})
    el(root,"title").text=f"潮汐邮栈 / {title} / {deal.code}"
    txt(root,12,15,"潮 汐 邮 栈    /    河 运 邮 务",3.3,letter_spacing=.4,font_weight=650)
    txt(root,198,15,f"航次  {deal.code}     {number} / 2",3.1,text_anchor="end")
    line(root,12,19,198,19)
    txt(root,12,35,title,10,font_family=SERIF,font_weight=700)
    txt(root,12,44,subtitle,3.3)
    return root


def cut_box(root,x,y,w,h):
    el(root,"rect",x=x,y=y,width=w,height=h,fill="none",stroke=INK,
       stroke_width=.28,stroke_dasharray="1.5 1")


def footer(root,number):
    line(root,12,282,198,282)
    txt(root,12,288,"A4  ·  原尺寸单面打印   /   虚线裁剪",2.9)
    line(root,139,287,159,287)
    line(root,139,286,139,288)
    line(root,159,286,159,288)
    txt(root,161,288,"校准 20 mm",2.6)
    txt(root,198,288,f"{number:02d}",3.3,text_anchor="end",font_weight=700)


def cards_page(deal):
    root = sheet(deal,"沿河邮牌",1,f"沿虚线裁下 {len(deal.cards)} 张。按编号从左到右排成一行，全部正面朝上。")
    for i,(mark,weight) in enumerate(deal.cards):
        x,y=12+62*(i%3),53+47*(i//3)
        g = el(root,"g",transform=f"translate({x} {y})",data_card=i+1,
               data_mark=mark,data_weight=weight)
        cut_box(g,0,0,62,47)
        txt(g,4,7,f"邮牌   {i+1:02d}",3,font_weight=600)
        txt(g,58,7,f"{mark}  /  {NAMES[mark]}",3.3,text_anchor="end")
        line(g,4,10,58,10)
        stamp(g,18,26,mark,.95)
        txt(g,48,29,weight,12,font_family=SERIF,text_anchor="middle")
        txt(g,48,36,"单牌邮重",2.8,text_anchor="middle")
        txt(g,4,43,"同顶章或同堆总重可并",2.8,fill=RED)
    y=53+47*((len(deal.cards)+2)//3)
    if y < 240:
        txt(root,12,y+14,"河道收拢",4.8,font_family=SERIF,font_weight=700)
        txt(root,12,y+22,"例：锚 2 与桥 2 相邻，可因两堆邮重相同合并。",3.4)
        txt(root,12,y+29,"把桥堆放在上面，新堆为桥 4；把锚堆放在上面，新堆为锚 4。",3.4)
    txt(root,12,251,"拼堆时",4.8,font_family=SERIF,font_weight=700)
    txt(root,12,259,"只看相邻两堆。顶牌纹章相同，或两堆总重相等，即可整堆相叠。",3.5)
    txt(root,12,266,"任选一堆置顶。新顶章取自顶牌，总重相加；可扇开下层牌数重。",3.5)
    txt(root,12,273,"合并或封存后将两侧靠拢，河道次序保持。封存条件见第 2 页。",3.5)
    footer(root,1)
    return root


def journal_page(deal):
    root = sheet(deal,"到站单与航行簿",2,"剪下三张到站单，按序放在河道旁。每次只处理最前面的一单。")
    for i,(mark,weight) in enumerate(deal.orders):
        x = 12+62*i
        g = el(root,"g",transform=f"translate({x} 54)",data_ticket=i+1,
               data_mark=mark,data_weight=weight)
        cut_box(g,0,0,62,41)
        txt(g,4,8,f"第 {i+1} 站",4.2,font_weight=700)
        txt(g,58,8,"到站封存",2.8,text_anchor="end",fill=RED)
        line(g,4,12,58,12)
        stamp(g,14,26,mark,.66)
        txt(g,25,24,f"{mark} · {NAMES[mark]}",4.5)
        txt(g,25,33,f"总重  {weight}",4.5,font_weight=700)
    txt(root,12,109,"签收与停航",4.8,font_family=SERIF,font_weight=700)
    txt(root,12,118,"任选一堆，顶章与总重均吻合下一单时，可连堆带单移出河道。",3.5)
    txt(root,12,125,"亦可暂不签收，继续合并。三单封存、河道清空即胜；无合法步即停航。",3.5)
    txt(root,12,140,"航行记录",5.8,font_family=SERIF,font_weight=700)
    txt(root,198,140,"每步填动作前的位置号，由左起从 1 重数。",3.1,text_anchor="end")
    el(root,"rect",x=12,y=145,width=186,height=8,fill=INK)
    for x,label in [(14,"步"),(29,"动作（L / R / S）"),(79,"位置"),(99,"合后顶章 / 总重"),(147,"封单或河道备注")]:
        txt(root,x,150.6,label,3.15,fill="white")
    for i in range(12):
        y=153+i*8
        txt(root,14,y+5.6,f"{i+1:02d}",3.05)
        line(root,12,y+8,198,y+8,color="#768787",weight=.2)
    for x in (26,76,96,144):
        line(root,x,153,x,249,color="#a0aaaa",weight=.2)
    txt(root,12,261,"L3 / R3",3.6,font_weight=700)
    txt(root,34,261,"合并第 3、4 堆，L 留左堆在上，R 留右堆在上。",3.4)
    txt(root,12,269,"S3",3.6,font_weight=700)
    txt(root,34,269,"封存第 3 堆；记录动作后，可回到同航次终端复盘。",3.4)
    footer(root,2)
    return root


PAGE_NAMES = ("cards.svg", "journal.svg")


def stage_edition(store, pages):
    """A completed edition has a stable path even after another print run."""
    digest = hashlib.sha256()
    for name, data in sorted(pages.items()):
        digest.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    final = store/digest.hexdigest()
    if final.exists():
        if any((final/name).read_bytes() != data for name, data in pages.items()):
            raise ValueError("存档版纸样已被外部修改，请另选输出目录")
        return final
    with tempfile.TemporaryDirectory(dir=store) as temporary:
        work = Path(temporary)
        edition = work/"edition"
        edition.mkdir()
        for name, data in pages.items():
            (edition/name).write_bytes(data)
        edition.rename(final)
    return final


def publish_directory(directory, pages):
    # flock serializes first-time migration from V1 ordinary SVG files as well
    # as simultaneous print commands. Only the final pointer selects a new pair.
    try:
        import fcntl
    except ImportError as exc:
        raise ValueError("当前系统请把输出路径设为 .zip 文件") from exc
    directory.mkdir(parents=True, exist_ok=True)
    lock = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        store = directory/".tidal-post"
        current = store/"current"
        if store.is_symlink():
            raise ValueError("纸样存储目录指向外部，请另选目录")
        has_legacy = False
        for name in PAGE_NAMES:
            path = directory/name
            if path.is_symlink() and os.readlink(path) != ".tidal-post/current/"+name:
                raise ValueError(f"{name} 是其他符号链接，请另选目录")
            if path.exists():
                if not path.is_file() or not os.access(path, os.W_OK):
                    raise ValueError(f"{name} 不可写，保留原纸样")
                if not path.is_symlink():
                    has_legacy = True
        store.mkdir(exist_ok=True)
        edition = stage_edition(store, pages)
        with tempfile.TemporaryDirectory(dir=store) as temporary:
            work = Path(temporary)
            if has_legacy:
                # If interrupted halfway through converting V1 names into
                # aliases, both still resolve to the exact previous edition.
                old_pages = {name:(directory/name).read_bytes() for name in PAGE_NAMES
                             if (directory/name).exists()}
                old = stage_edition(store, old_pages)
                (work/"old").symlink_to(old.name)
                (work/"old").replace(current)
            for name in PAGE_NAMES:
                target = directory/name
                if not target.is_symlink():
                    alias = work/name
                    alias.symlink_to(".tidal-post/current/"+name)
                    alias.replace(target)
            (work/"next").symlink_to(edition.name)
            (work/"next").replace(current)
        return edition
    finally:
        os.close(lock)


def print_pack(deal, destination):
    pages = {name: ET.tostring(page, encoding="utf-8", xml_declaration=True)
             for name, page in zip(PAGE_NAMES, (cards_page(deal), journal_page(deal)))}
    if destination.suffix.lower() != ".zip" or destination.is_dir():
        return publish_directory(destination, pages)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        path = Path(temporary)/"pack.zip"
        with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED) as pack:
            for name, data in pages.items():
                pack.writestr(name, data)
        path.replace(destination)
    return destination
