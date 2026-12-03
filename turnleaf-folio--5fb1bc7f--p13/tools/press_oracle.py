"""Read a press PDF geometrically, without importing the authoring or projection code."""
import argparse, hashlib, json
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1]
MM=72/25.4
def get_rectangles(page):
    return [d['rect'] for d in page.get_drawings() if d['type']=='s' and len(d['items'])==1 and d['items'][0][0]=='re']
def letters_at(page,x,y,cell_w,row_h):
    area=fitz.Rect(x-cell_w*.47,y-row_h*.34,x+cell_w*.47,y+row_h*.34)
    words=[v for v in page.get_text("words") if area.contains(fitz.Rect(v[:4]))]
    if not words:return "",None
    words.sort(key=lambda v:v[0])
    b=fitz.Rect(words[0][:4])
    for v in words[1:]:b.include_rect(fitz.Rect(v[:4]))
    return "".join(v[4] for v in words),b
def verify(pdf,recipe,reader,images,controls):
    p=json.loads(Path(recipe).read_text());f=fitz.open(pdf)
    assert len(f)==2
    front,back=f[0],f[1]
    for sheet in (front,back):
        assert abs(sheet.rect.width/MM-297)<.25 and abs(sheet.rect.height/MM-210)<.25
    rectangles=get_rectangles(front)
    frame=max(rectangles,key=lambda r:r.get_area())
    panel=frame.width/3;cw=panel/p['cols'];rh=frame.height/p['rows']
    assert abs(panel/MM-88)<.1 and abs(rh/MM-21)<.1
    def cuts(page):
        return [r for r in get_rectangles(page) if abs(r.height/MM-14.5)<.1 and abs((cw-r.width)/MM-5.6)<.1]
    holes=cuts(front);backholes=cuts(back)
    assert len(holes)==sum(map(len,p["windows"].values()))==len(backholes)
    register=[]
    for hole in holes:
        flip=fitz.Rect(front.rect.width-hole.x1,hole.y0,front.rect.width-hole.x0,hole.y1)
        delta=min(max(abs(a-b) for a,b in zip(flip,candidate))/MM for candidate in backholes)
        assert delta<.15
        register.append(delta)
    rulers=[d["rect"].width/MM for d in front.get_drawings() if d["type"]=="s" and d["rect"].height<.05 and abs(d["rect"].width/MM-50)<.15]
    assert len(rulers)==1
    # Walk the material forwards. Mark each panel location by its metric location in the PDF.
    def read(folds, wrong_back=False):
        grid=[]; margins=[]
        for row in range(p["rows"]):
            y=frame.y0+(row+.5)*rh
            line=[]
            for col in range(p["cols"]):
                x=frame.x0+panel+(col+.5)*cw
                word,bounds=letters_at(front,x,y,cw,rh)
                for wing in folds:
                    hinge=frame.x0+panel*(1 if wing=="L" else 2)
                    origin=2*hinge-x
                    cut=next((r for r in holes if r.contains(fitz.Point(origin,y))),None)
                    if cut is not None:
                        if bounds is not None:
                            aperture=fitz.Rect(2*hinge-cut.x1,cut.y0,2*hinge-cut.x0,cut.y1)
                            margins.append(min(bounds.x0-aperture.x0,aperture.x1-bounds.x1,bounds.y0-aperture.y0,aperture.y1-bounds.y1)/MM)
                    else:
                        bx=origin if wrong_back else front.rect.width-origin
                        word,bounds=letters_at(back,bx,y,cw,rh)
                        if bounds is not None:bounds=fitz.Rect(bounds.x0+x-bx,bounds.y0,bounds.x1+x-bx,bounds.y1)
                line.append(word)
            grid.append(line)
        return grid,margins
    modes={"as_printed":0,"reverse_fold_order":0,"unmirrored_back":0,"flat_base_only":0}
    outputs=[]; margins=[]
    for state in p["states"]:
        assert all(w in ("L","R") for w in state["folds"])
        for mode in modes:
            folds=state["folds"]
            if mode=="reverse_fold_order":folds=folds[::-1]
            if mode=="flat_base_only":folds=[]
            lines,gaps=read(folds,mode=="unmirrored_back")
            modes[mode]+=sum(a!=b for r,s in zip(lines,state["lines"]) for a,b in zip(r,s))
            if mode=="as_printed": outputs.append({"state":state["name"],"lines":lines});margins+=gaps
    assert modes["as_printed"]==0
    if controls:assert all(v>0 for k,v in modes.items() if k!="as_printed")
    assert not margins or min(margins)>.5
    booklet=fitz.open(reader)
    assert len(booklet)==len(outputs)
    for pg,s in zip(booklet,p['states']):
        backgrounds=[d['rect'] for d in pg.get_drawings() if d['type']=='f' and d['items'][0][0]=='re']
        area=max(backgrounds,key=lambda r:r.get_area())
        unit=area.width/460
        for r,row in enumerate(s['lines']):
            for c,expected in enumerate(row):
                w=394/p['cols'];h=197/p['rows']
                left=area.x0+(33+c*w)*unit;top=area.y0+(65+r*h)*unit
                found=[v for v in pg.get_text('words') if left<(v[0]+v[2])/2<left+w*unit and
                    top+h*.2*unit < (v[1]+v[3])/2 < top+h*.72*unit]
                assert "".join(v[4] for v in sorted(found,key=lambda v:v[0]))==expected,(found,expected)
    if images:
        for i,pg in enumerate(f):pg.get_pixmap(matrix=fitz.Matrix(1.21,1.21)).save(ROOT/'evidence'/f'printed-{i+1}.png')
        booklet[-1].get_pixmap(matrix=fitz.Matrix(1.15,1.15)).save(ROOT/'evidence/printed-reading.png')
    return {"file":str(Path(pdf).name),"sha256":hashlib.sha256(Path(pdf).read_bytes()).hexdigest(),"page_mm":[round(front.rect.width/MM,3),round(front.rect.height/MM,3)],"ruler_mm":round(rulers[0],3),"windows":len(holes),"max_front_back_window_offset_mm":round(max(register,default=0),4),"min_visible_ink_aperture_clearance_mm":round(min(margins),3) if margins else None,"mismatched_cell_counts":modes,"press_pages":len(f),"reader_pages":len(booklet),"forward_reconstructions":outputs,"physical_printer_trial":False}
if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--pdf",default=ROOT/"exports/duplex.pdf");parser.add_argument("--recipe",default=ROOT/"exports/recipe.json");parser.add_argument("--reader",default=ROOT/"exports/readings.pdf");parser.add_argument("--images",action="store_true");parser.add_argument("--controls",action="store_true");a=parser.parse_args()
    print(json.dumps(verify(a.pdf,a.recipe,a.reader,a.images,a.controls),ensure_ascii=False,indent=2))
