"""Recover an upright pattern on a known grid from duplicated printed marks."""
import argparse
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np
import pymupdf as pdf
from scipy.ndimage import maximum_filter

MM = 72 / 25.4
PX_PER_MM = 2
MIN_MATCH = .76
MIN_GAP = .25
FORM = "seamsheet-locks-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_config(raw, doc):
    if not isinstance(raw, dict) or set(raw) - {"rows","columns","overlap_mm","trim_mm","pages"}:
        raise ValueError("geometry must be an object with documented fields")
    rows, cols = raw.get("rows"), raw.get("columns")
    if any(type(n) is not int or not 1 <= n <= 3 for n in (rows, cols)):
        raise ValueError("rows and columns must each be 1..3")
    pages = raw.get("pages", list(range(1,len(doc)+1)))
    if (not isinstance(pages,list) or not 2 <= len(pages) <= rows*cols or
        any(type(p) is not int or not 1 <= p <= len(doc) for p in pages) or len(set(pages)) != len(pages)):
        raise ValueError("select two or more distinct 1-based tile pages that fit the grid")

    def dimensions(key, default, count):
        values = raw.get(key, default)
        if (not isinstance(values,list) or len(values)!=count or
            any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in values)):
            raise ValueError(f"{key} must contain {count} finite nonnegative millimetre values")
        return [float(v) for v in values]

    ox,oy = dimensions("overlap_mm",None,2)
    l,t,r,b = dimensions("trim_mm",[0]*4,4)
    base = doc[pages[0]-1].rect
    for p in pages:
        page=doc[p-1]
        if (page.rotation or page.cropbox!=page.mediabox or page.mediabox.tl!=pdf.Point(0,0)
            or abs(page.rect.width-page.mediabox.width)>.001 or abs(page.rect.height-page.mediabox.height)>.001):
            raise ValueError("use upright pages with origin (0,0), standard PDF units and coincident CropBox/MediaBox")
        if max(abs(page.rect.width-base.width),abs(page.rect.height-base.height))>.001:
            raise ValueError("selected tiles have different physical page sizes")
        if page.first_annot or page.first_widget:
            raise ValueError("flatten annotation and form appearances before processing")
    trim=pdf.Rect(l*MM,t*MM,base.width-r*MM,base.height-b*MM)
    for span,overlap,n in [(trim.width/MM,ox,cols),(trim.height/MM,oy,rows)]:
        if not 10<=span<=500 or overlap>=span/2 or (n>1 and overlap<3):
            raise ValueError("trimmed sides must be 10..500 mm, with 3 mm to under half a side of overlap on tiled axes")
    return {"rows":rows,"columns":cols,"pages":pages,"trim_mm":[l,t,r,b],"overlap_mm":[ox,oy]},trim


def strips(doc,cfg,trim):
    ox,oy=cfg["overlap_mm"]
    w,h=[round(v/MM*PX_PER_MM) for v in (trim.width,trim.height)]
    # Render the visible tile, then sample its exact physical rectangle at regular centres.
    matrix=pdf.Matrix(PX_PER_MM/MM,PX_PER_MM/MM)
    def indices(start,span,n,origin,limit):
        physical=start+(np.arange(n)+.5)*span/n
        return np.clip(np.floor(physical*PX_PER_MM/MM).astype(int)-origin,0,limit-1)
    edges=[]
    for p in cfg["pages"]:
        pix=doc[p-1].get_pixmap(matrix=matrix,clip=trim,colorspace=pdf.csGRAY,alpha=False,annots=False)
        pixels=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width)
        y=indices(trim.y0,trim.height,h,pix.y,pix.height)
        x=indices(trim.x0,trim.width,w,pix.x,pix.width)
        ink=pixels[np.ix_(y,x)]<226
        nx=max(1, round(w*ox*MM/trim.width))
        ny=max(1, round(h*oy*MM/trim.height))
        parts=[ink[:,-nx:],ink[:,:nx],ink[-ny:,:],ink[:ny,:]]
        edges.append([(part,maximum_filter(part,size=3), int(part.sum())) for part in parts])
    return edges


def compare(a,b):
    ink_a,dil_a,na=a
    ink_b,dil_b,nb=b
    # A blank strip is neutral only if its partner is also blank.
    def informative(ink,count):
        return count>=8 and count < ink.size*.65
    va,vb=informative(ink_a,na),informative(ink_b,nb)
    if not va and not vb:
        return 0., "uninformative", None
    if not va or not vb:
        return -1., "conflict", 0.
    recall_a=(ink_a & dil_b).sum()/na
    recall_b=(ink_b & dil_a).sum()/nb
    match=float(min(recall_a,recall_b))
    return 2*match-1, "supported" if match>=MIN_MATCH else "conflict", match


def edge_map(rows,cols):
    result=[]
    for i in range(rows*cols):
        if i%cols+1<cols:
            result.append((i,i+1,0))
        if i//cols+1<rows:
            result.append((i,i+cols,1))
    return result


def lock_map(locks,context,cfg):
    if locks is None:
        return {}
    if (not isinstance(locks,dict) or set(locks)!={"format","context","placements"}
        or locks["format"]!=FORM or locks["context"]!=context or not isinstance(locks["placements"],list)):
        raise ValueError("locks must use this run's locks-template.json and context")
    result={}
    for item in locks["placements"]:
        if not isinstance(item,dict) or set(item)!={"row","column","page"}:
            raise ValueError("each placement requires row, column, page (null for a hole)")
        row,col,page=item["row"],item["column"],item["page"]
        if type(row) is not int or type(col) is not int or not (1<=row<=cfg["rows"] and 1<=col<=cfg["columns"]):
            raise ValueError("lock outside grid")
        i=(row-1)*cfg["columns"]+col-1
        if i in result or (page is not None and
                (type(page) is not int or page not in cfg["pages"] or page in result.values())):
            raise ValueError("lock uses an invalid or duplicate cell/page")
        result[i]=page
    if list(result.values()).count(None)>cfg["rows"]*cfg["columns"]-len(cfg["pages"]):
        raise ValueError("more hole locks than missing pages")
    return result


def rank(cfg, edges, scores, locks):
    n=cfg["rows"]*cfg["columns"]
    ids=cfg["pages"]
    holes=n-len(ids)
    seq=itertools.permutations(range(1,n+1))
    top=[]
    count=0
    contenders=[]
    best_seen=-math.inf
    while batch:=list(itertools.islice(seq,8192)):
        arr=np.array(batch,dtype=np.uint8)
        # For indistinguishable holes retain one canonical ordering.
        if holes>1:
            canonical=np.ones(len(arr),dtype=bool)
            for k in range(len(ids)+1,n):
                canonical &= (arr==k).argmax(1)<(arr==k+1).argmax(1)
            arr=arr[canonical]
        arr[arr>len(ids)]=0
        for i,p in locks.items():
            arr=arr[arr[:,i]==(ids.index(p)+1 if p is not None else 0)]
        if not len(arr):
            continue
        totals=np.zeros(len(arr))
        for i,j,d in edges:
            totals+=scores[d,arr[:,i],arr[:,j]]
        count+=len(arr)
        # Keep every layout inside the decision margin. The running best can
        # only rise, so layouts discarded here cannot return to the final set.
        best_seen=max(best_seen,float(totals.max()))
        near=(best_seen-totals)<MIN_GAP
        if near.any():
            contenders.append((totals[near],arr[near]))
        best=np.argsort(-totals,kind="stable")[:5]
        top.extend((float(totals[k]),arr[k].tolist()) for k in best)
        top=sorted(top,key=lambda item:(-item[0],item[1]))[:5]
    near=np.concatenate([layouts[(best_seen-totals)<MIN_GAP] for totals,layouts in contenders])
    return top,count,near


def review_anchor(near,cfg):
    """Minimise the largest remaining group after one known page/cell observation."""
    if len(near)<2:
        return None
    ids=cfg["pages"]
    best=None
    for cell in range(near.shape[1]):
        counts=np.bincount(near[:,cell],minlength=len(ids)+1)
        if np.count_nonzero(counts)<2:
            continue
        worst=int(counts.max())
        key=(worst,int(counts @ counts),cell)
        if best is None or key<best[0]:
            best=(key,cell,counts)
    if best is None:
        return None
    _,cell,counts=best
    row,col=divmod(cell,cfg["columns"])
    options=[]
    for index,count in enumerate(counts):
        if count:
            page=ids[index-1] if index else None
            options.append({"page":page,"near_layouts":int(count),
                            "lock_file":f"anchor-r{row+1}-c{col+1}-p{page or 'hole'}.json"})
    return {"row":row+1,"column":col+1,"options":options,"worst_remaining":int(counts.max())}


def recover(doc,raw,source_hash,locks=None):
    cfg,trim=parse_config(raw,doc)
    context=digest((source_hash+json.dumps(cfg,sort_keys=True)).encode())
    fixed=lock_map(locks,context,cfg)
    rows,cols=cfg["rows"],cfg["columns"]
    ids=cfg["pages"]
    parts=strips(doc,cfg,trim)
    n=len(parts)
    scores=np.zeros((2,n+1,n+1))
    details={}
    for d,ia,ib in [(0,0,1),(1,2,3)]:
        for i,a in enumerate(parts,1):
            for j,b in enumerate(parts,1):
                if i!=j:
                    val,kind,match=compare(a[ia],b[ib])
                    scores[d,i,j]=val
                    details[d,i,j]=(kind,match)
    edges=edge_map(rows,cols)
    top,count,near=rank(cfg,edges,scores,fixed)
    def as_grid(layout):
        pages=[ids[q-1] if q else None for q in layout]
        return [pages[i:i+cols] for i in range(0,len(pages),cols)]
    best,layout=top[0]
    gap=best-top[1][0] if len(top)>1 else None
    seams=[]
    graph={p:set() for p in ids}
    for i,j,d in edges:
        a,b=layout[i],layout[j]
        if not a or not b:
            continue
        kind,match=details[d,a,b]
        a,b=ids[a-1],ids[b-1]
        seams.append({"from":a,"to":b,"direction":["right","down"][d],"kind":kind,"match":match})
        if kind=="supported":
            graph[a].add(b)
            graph[b].add(a)
    reached=set()
    pending=[ids[0]]
    while pending:
        p=pending.pop()
        if p not in reached:
            reached.add(p)
            pending.extend(graph[p]-reached)
    issues=[]
    if len(reached)<len(ids):
        issues.append("disconnected-evidence")
    if any(s["kind"]=="conflict" for s in seams):
        issues.append("conflicting-seam")
    if gap is not None and gap<MIN_GAP:
        issues.append("ambiguous-layout")
    report={"format":"seamsheet-report-v1","input_sha256":source_hash,"context":context,
        "geometry":cfg,"status":"review" if issues else "resolved","issues":issues,
        "layouts_scored":count,"near_layouts":len(near),"suggested_anchor":review_anchor(near,cfg),"locks_applied":locks["placements"] if locks else [],
        "layout":as_grid(layout),"alternatives":[{"score":round(s,6),"grid":as_grid(v)} for s,v in top[1:]],
        "score":round(best,6),"runner_up_gap":None if gap is None else round(gap,6),
        "seams":seams,"holes":sum(not q for q in layout)}
    return report,trim


def coverage(report,trim):
    cfg=report["geometry"]
    dx=trim.width-cfg["overlap_mm"][0]*MM
    dy=trim.height-cfg["overlap_mm"][1]*MM
    page_rect=pdf.Rect(0,0,dx*(cfg["columns"]-1)+trim.width,dy*(cfg["rows"]-1)+trim.height)
    tiles=[]
    for r,row in enumerate(report["layout"]):
        for c,p in enumerate(row):
            if p is not None:
                x,y=c*dx,r*dy
                tiles.append((p,pdf.Rect(x,y,x+trim.width,y+trim.height)))
    # Split at tile boundaries. Each subrectangle is included once, even beside a hole.
    xs=sorted({0.,page_rect.x1,*[v for _,t in tiles for v in (t.x0,t.x1)]})
    ys=sorted({0.,page_rect.y1,*[v for _,t in tiles for v in (t.y0,t.y1)]})
    regions=[]
    for y,yy in zip(ys,ys[1:]):
        for x,xx in zip(xs,xs[1:]):
            center=pdf.Point((x+xx)/2,(y+yy)/2)
            owner=next(((p,t) for p,t in tiles if center in t),None)
            region=pdf.Rect(x,y,xx,yy)
            if regions and regions[-1][0]==owner and regions[-1][1].y0==y:
                regions[-1][1].x1=xx
            else:
                regions.append((owner,region))
    return page_rect,regions


def export(doc,report,trim,output):
    sheet,regions=coverage(report,trim)
    manifest=[]
    with pdf.open() as assembled:
        page=assembled.new_page(width=sheet.width,height=sheet.height)
        # Install the label font directly in this page's resource scope before
        # importing any pattern forms, which can use the same base font name.
        for owner,dest in regions:
            if owner is None:
                page.draw_rect(dest,color=None,fill=(.98,.94,.88))
                if dest.width>110 and dest.height>22:
                    size=min(24,dest.height*.42,dest.width*.11)
                    label="MISSING TILE"
                    fontfile=str(Path(__file__).with_name("assets")/"marker.ttf")
                    font=pdf.Font(fontfile=fontfile)
                    w=font.text_length(label,fontsize=size)
                    pos=pdf.Point((dest.x0+dest.x1-w)/2,(dest.y0+dest.y1)/2+size*.35)
                    page.insert_text(pos,label,fontsize=size,fontname="SSMarker",fontfile=fontfile,color=(.56,.2,.1))
        for owner,dest in regions:
            entry={"destination_pt":list(dest)}
            if owner:
                p,t=owner
                clip=dest+(trim.x0-t.x0,trim.y0-t.y0,trim.x0-t.x0,trim.y0-t.y0)
                page.show_pdf_page(dest,doc,p-1,clip=clip,keep_proportion=False)
                entry.update(page=p,source_pt=list(clip))
            else:
                entry.update(page=None)
            manifest.append(entry)
        assembled.save(output,deflate=True,garbage=4,no_new_id=True)
    return {"size_mm":[sheet.width/MM,sheet.height/MM],"regions":manifest}


def run(source,config,out,locks=None,accept_holes=False):
    if out.exists():
        raise ValueError("output directory exists; choose a new directory")
    data=source.read_bytes()
    if not data.startswith(b"%PDF-"):
        raise ValueError("input must be a PDF")
    with pdf.open(stream=data,filetype="pdf") as doc:
        if doc.needs_pass:
            raise ValueError("decrypt the pattern PDF first")
        report,trim=recover(doc,config,digest(data),locks)
        ready=report["status"]=="resolved" and (accept_holes or not report["holes"])
        report["export_status"]="written" if ready else ("confirm-holes" if report["status"]=="resolved" else "withheld")
        out.mkdir(parents=True)
        generated=[]
        try:
            anchor=report["suggested_anchor"]
            if anchor:
                for option in anchor["options"]:
                    lock={"format":FORM,"context":report["context"],"placements":[*report["locks_applied"],
                          {"row":anchor["row"],"column":anchor["column"],"page":option["page"]}]}
                    path=out/option["lock_file"]
                    generated.append(path)
                    path.write_text(json.dumps(lock,indent=2)+"\n",encoding="utf-8")
            if ready:
                report["composite"]=export(doc,report,trim,out/"assembled.pdf")
            for name,value in [("report.json",report),("locks-template.json",{"format":FORM,"context":report["context"],"placements":[]})]:
                (out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        except Exception:
            for path in generated:
                path.unlink(missing_ok=True)
            for name in ["report.json","locks-template.json","assembled.pdf"]:
                (out/name).unlink(missing_ok=True)
            out.rmdir()
            raise
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("geometry",type=Path,help="JSON tile geometry in millimetres")
    parser.add_argument("output",type=Path,help="new directory")
    parser.add_argument("--locks",type=Path)
    parser.add_argument("--accept-holes",action="store_true",help="export an incomplete sheet with missing areas marked")
    args=parser.parse_args()
    try:
        raw=json.loads(args.geometry.read_text())
        locks=json.loads(args.locks.read_text()) if args.locks else None
        report=run(args.source,raw,args.output,locks,args.accept_holes)
    except (ValueError,OSError,RuntimeError) as e:
        parser.exit(2,f"seamsheet: {e}\n")
    print(f"{report['status']} | {report['export_status']} | {report['layouts_scored']} layouts")
    for row in report["layout"]:
        print(" ".join(f"{p or '--':>3}" for p in row))
    if anchor:=report["suggested_anchor"]:
        print(f"{report['near_layouts']} close layouts. Check row {anchor['row']}, column {anchor['column']}:")
        for option in anchor["options"]:
            print(f"  page {option['page'] or 'hole'}: {option['near_layouts']} layouts; --locks {args.output/option['lock_file']}")
    for issue in report["issues"]:
        print(issue)
    return 0 if report["export_status"]=="written" else 3


if __name__=="__main__":
    sys.exit(main())
