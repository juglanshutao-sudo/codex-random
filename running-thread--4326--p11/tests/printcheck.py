from pathlib import Path
from subprocess import run
from xml.etree import ElementTree as ET
from tempfile import TemporaryDirectory
import fitz
src=Path('fixtures/handkerchief.svg').resolve()
with TemporaryDirectory() as td:
    out=Path(td)/'print.pdf'
    run(['inkscape',str(src),'--export-type=pdf','--export-filename='+str(out)],check=True,capture_output=True)
    doc=fitz.open(out);p=doc[0];mm=lambda n:n*25.4/72
    assert len(doc)==1
    assert abs(mm(p.rect.width)-210)<.001 and abs(mm(p.rect.height)-297)<.001
    sizes=[]
    for path in p.get_drawings():
        for seg in path['items']:
            if seg[0]=='l':
                a,b=seg[1:3];sizes.append(mm(abs(a-b)))
    count=sum(abs(d-5)<.001 for d in sizes)
    assert count==338 and sum(abs(d-50)<.001 for d in sizes)==1
    print(f'Inkscape PDF → PyMuPDF：{len(doc)} 页，{mm(p.rect.width):.3f} × {mm(p.rect.height):.3f} mm；独立读取 {count} 条 5 mm 成品针段，1 条 50 mm 标尺。')

# Independent XML consumer and rendered glyph bounds on the registered A4 page.
with TemporaryDirectory() as td:
    title="蓝"*40
    src=Path(td)/"long.svg"
    js="const e=require('./engine');process.stdout.write(e.paper(e.analyze({...e.presets[0],name:'蓝'.repeat(40)})))"
    src.write_bytes(run(["node","-e",js],check=True,capture_output=True).stdout)
    ET.parse(src)
    pdf=Path(td)/"long.pdf"
    run(["inkscape",str(src),"--export-type=pdf","--export-filename="+str(pdf)],check=True,capture_output=True)
    with fitz.open(pdf) as doc:
        first=doc[0]
        lines=[line for block in first.get_text("dict")["blocks"] if "lines" in block for line in block["lines"]]
        line=next(l for l in lines if title in "".join(s["text"] for s in l["spans"]))
        x0,y0,x1,y1=line["bbox"]
        assert 0<=x0<x1<first.rect.width and 0<=y0<y1<first.rect.height
        print(f"40 字中文标题完整回读，实际墨迹所在行位于 {mm(x0):.2f} 至 {mm(x1):.2f} mm，未越 A4 右边界。")
