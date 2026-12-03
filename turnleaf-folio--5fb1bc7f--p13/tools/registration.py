"""Digital sensitivity to a measured rear-print translation and uniform scale.
All shifts are in the coordinate frame of the FRONT page as seen through light.
Read nominal cuts and word bounds from the delivered PDF; never call the solver.
"""
import argparse, json, math
from pathlib import Path
import fitz
from press_oracle import get_rectangles, letters_at, MM, ROOT

def sensitivity(pdf,recipe,dx=0,dy=0,ruler=50,front_ruler=50):
    if not all(math.isfinite(v) for v in [dx,dy,ruler,front_ruler]) or not (25<=ruler<=75 and 25<=front_ruler<=75):
        raise ValueError("位移必须有限，两面标尺须在 25–75 mm")
    p=json.loads(Path(recipe).read_text());f=fitz.open(pdf)
    if len(f)!=2:raise ValueError("需要正版、背版共两页")
    a,b=f[0],f[1]
    frame=max(get_rectangles(a),key=lambda r:r.get_area())
    panel=frame.width/3;cw=panel/p['cols'];rh=frame.height/p['rows']
    holes=[r for r in get_rectangles(a) if abs(r.height/MM-14.5)<.1 and abs((cw-r.width)/MM-5.6)<.1]
    assert len(holes)==sum(len(v) for v in p["windows"].values())
    front_scale=front_ruler/50
    scale=ruler/front_ruler
    # Identify the actual 4 mm registration strokes, then take the upper-left centre.
    crosses=[d["rect"] for d in a.get_drawings() if d["type"]=="s" and abs(d["rect"].width/MM-4)<.03 and d["rect"].height<.03]
    if len(crosses)!=4:raise ValueError("未找到四个定位十字")
    mark=min(crosses,key=lambda r:(round(r.y0,1),r.x0))
    anchor=[(mark.x0+mark.x1)/2,mark.y0]
    def reflect(r,axis):return fitz.Rect(2*axis-r.x1,r.y0,2*axis-r.x0,r.y1)
    def rear_shift(r):
        return fitz.Rect(*[anchor[k%2]+(v-anchor[k%2])*scale+(dx if k%2==0 else dy)*MM/front_scale for k,v in enumerate(r)])
    rows=[]
    for s in p["states"]:
        for r,words in enumerate(s["lines"]):
            y=frame.y0+(r+.5)*rh
            for c,expected in enumerate(words):
                x=frame.x0+panel+(c+.5)*cw
                word,ink=letters_at(a,x,y,cw,rh);surface="C-F";through=[]
                for side in s['folds']:
                    hinge=frame.x0+(1 if side=="L" else 2)*panel
                    unfolded=2*hinge-x
                    cut=next((hole for hole in holes if hole.contains(fitz.Point(unfolded,y))),None)
                    if cut is not None:through.append(reflect(cut,hinge))
                    else:
                        surface=side+"-B";through=[]
                        word,bounds=letters_at(b,a.rect.width-unfolded,y,cw,rh)
                        if bounds is None:raise ValueError("背版物理格缺少文字")
                        unfolded_ink=reflect(bounds,a.rect.width/2)
                        ink=reflect(rear_shift(unfolded_ink),hinge)
                if word!=expected:raise ValueError(f"{s['name']} {r+1}.{c+1} 原始 PDF 与配方要求不符")
                cell=fitz.Rect(x-cw/2,y-rh/2,x+cw/2,y+rh/2)
                visible=fitz.Rect(cell)
                for aperture in through:visible.intersect(aperture)
                clearance=min(ink.x0-visible.x0,visible.x1-ink.x1,ink.y0-visible.y0,visible.y1-ink.y1)/MM*front_scale
                rows.append({"state":s["name"],"row":r+1,"col":c+1,"surface":surface,"word":word,"apertures":len(through),"clearance_mm":round(clearance,3),"intersects_boundary":clearance<0})
    return {"type":"数字印版偏移模拟","model":"固定正面裁切和折线；背版按两面标尺之比绕单点十字等比缩放，再按正视方向平移；同色字按 PDF 字框保守判定","input":{"front_view_dx_mm":dx,"front_view_dy_mm":dy,"back_ruler_mm":ruler,"front_ruler_mm":front_ruler},"positions":len(rows),"at_risk":sum(q["intersects_boundary"] for q in rows),"min_clearance_mm":min(q["clearance_mm"] for q in rows),"by_cell":rows}
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--pdf",default=ROOT/"exports/duplex.pdf");parser.add_argument("--recipe",default=ROOT/"exports/recipe.json")
    parser.add_argument("--dx",type=float,default=0);parser.add_argument("--dy",type=float,default=0);parser.add_argument("--ruler",type=float,default=50)
    parser.add_argument("--front-ruler",type=float,default=50);parser.add_argument("--record",type=Path,help="由试印记录页保存的 JSON，读取同一配方的标尺和单点十字偏移")
    a=parser.parse_args()
    origin="CLI 指定"
    if a.record:
        trial=json.loads(a.record.read_text())
        if trial.get("format")!="turnleaf-trial/1" or trial.get("project")!=json.loads(Path(a.recipe).read_text()):parser.error("记录与配方不匹配")
        m=trial["measurements"]
        try:a.dx,a.dy,a.ruler,a.front_ruler=[float(m[k]) for k in ["dx","dy","backRuler","frontRuler"]]
        except (KeyError,ValueError,TypeError):parser.error("记录缺少有限的四个毫米读数")
        origin={"digital":"用户标记为数字演练","paper":"用户标记为纸上实测"}[m["kind"]]
    print(json.dumps(sensitivity(a.pdf,a.recipe,a.dx,a.dy,a.ruler,a.front_ruler)|{"measurement_source":origin},ensure_ascii=False,indent=2))
