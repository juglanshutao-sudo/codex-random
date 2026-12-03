"""Locate printed black triangles from raster ink alone; simulate a four-mm reading port."""
from collections import Counter, deque
import json
from pathlib import Path
from statistics import mean
import fitz
from PIL import Image, ImageDraw

MM = 72/25.4
ZOOM = 8
PIX_MM = 1/(MM*ZOOM)

def raster(page, rect):
    pix=page.get_pixmap(matrix=fitz.Matrix(ZOOM,ZOOM),clip=fitz.Rect(*(v*MM for v in rect)),alpha=False)
    return Image.frombytes("RGB",(pix.width,pix.height),pix.samples), pix.x, pix.y

def ink_groups(page, top):
    image,x0,y0=raster(page,(10,top,288,top+2.8))
    # Only the triangle uses neutral black. All text, outline and joint inks are colored.
    points={(x,y) for y in range(image.height) for x in range(image.width)
            if max(image.getpixel((x,y)))<40 and len(set(image.getpixel((x,y))))==1}
    marks=[]
    while points:
        seed=points.pop();q=deque([seed]);g=[seed]
        while q:
            x,y=q.popleft()
            for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if p in points:
                    points.remove(p);q.append(p);g.append(p)
        if len(g)<100:continue
        xs,ys=zip(*g);ymax=max(ys)
        tip=[x for x,y in g if y>=ymax-1]
        width=(max(xs)-min(xs)+1)*PIX_MM
        height=(max(ys)-min(ys)+1)*PIX_MM
        assert 2.1<width<2.6 and 1.7<height<2.2,(width,height)
        marks.append({"tip_x_mm":round((x0+mean(tip)+.5)*PIX_MM,4),
                      "tip_y_mm":round((y0+ymax+.5)*PIX_MM,4),
                      "left_mm":round((x0+min(xs))*PIX_MM,4),
                      "right_mm":round((x0+max(xs)+1)*PIX_MM,4)})
    return sorted(marks,key=lambda m:m["tip_x_mm"])

def measure(doc,dest):
    template,=ink_groups(doc[0],44.6)
    # Red dashed vertical cut edges, measured from page 1, independent of the black arrow.
    notch,nx,ny=raster(doc[0],(107.5,42.25,114.5,49.65))
    counts=Counter()
    for y in range(notch.height):
        for x in range(notch.width):
            r,g,b=notch.getpixel((x,y))
            if r>1.7*g and g<115 and r<201:counts[x]+=1
    edges=[x for x,n in counts.items() if n>notch.height*.35]
    mid=notch.width/2
    left=(mean(x for x in edges if x<mid)+nx+.5)*PIX_MM
    right=(mean(x for x in edges if x>mid)+nx+.5)*PIX_MM
    centre=(left+right)/2
    assert abs(right-left-4)<.15
    edge_sample,ex,ey=raster(doc[0],(left-.2,41.5,right+.2,50.35))
    ys=[]
    for y in range(edge_sample.height):
        for x in range(edge_sample.width):
            xmm=(ex+x+.5)*PIX_MM
            if min(abs(xmm-left),abs(xmm-right))>.11:continue
            r,g,b=edge_sample.getpixel((x,y))
            if r>1.7*g and g<115 and r<201:
                ys.append((ey+y+.5)*PIX_MM)
                break
    top,bottom=min(ys),max(ys)
    assert abs((bottom-top)-8)<.25,(top,bottom)
    assert abs(centre-template["tip_x_mm"])<.14
    # The physical material from the left leader to each sheet's trimmed left edge.
    origins=[0,1040,2060,3120]
    # Oracle is the independent stage drawing: the five axes are 182.4 mm apart.
    expected=[134.4+182.4*i for i in range(5)]
    chosen={}
    readings=[]
    montage=Image.new("RGB",(600,190),"#f7f2e7");pen=ImageDraw.Draw(montage)
    for p,origin in enumerate(origins):
        for mark in ink_groups(doc[p+1],36.6):
            global_mm=origin*.24+mark["tip_x_mm"]-15
            j=min(range(5),key=lambda i:abs(expected[i]-global_mm))
            delta=global_mm-expected[j]
            assert abs(delta)<.15,(j,delta)
            axis=mark["tip_x_mm"]
            # At the true stop, even the broadest ink must fit the real traced port.
            wanted=expected[j]-origin*.24+15
            clearance=min(mark["left_mm"]-(wanted+left-centre),
                          wanted+right-centre-mark["right_mm"])
            assert clearance>.55 and 34<mark["tip_y_mm"]<42
            readings.append(dict(page=p+2,cue=j+1,tip_x_mm=axis,error_mm=round(delta,4),
                                 smallest_edge_clearance_mm=round(clearance,4)))
            if j not in chosen:
                # Derive the window from the actual marker and the template's measured
                # fixed sight axis. Do not place it at the theoretical cue.
                chosen[j]=(global_mm - (template["tip_x_mm"]-15))/.24
                view,_,_=raster(doc[p+1],(wanted+left-centre,42-(bottom-top),wanted+right-centre,42))
                view.thumbnail((77,136));x=16+j*116
                montage.paste(view,(x,24));pen.text((x,164),f"CUE {j+1}",fill="#253832")
    assert len(readings)==6 and len(chosen)==5
    pen.text((16,5),"A4 ink through the measured reading port",fill="#253832")
    montage.save(dest/"reading-port.png")
    result={"template_tip_x_mm":template["tip_x_mm"],"measured_port_left_mm":round(left,4),
            "measured_port_right_mm":round(right,4),"measured_port_height_mm":round(bottom-top,4),"template_axis_error_mm":round(template["tip_x_mm"]-111,4),
            "six_marks":readings,"trim_offsets_from_actual_ink_units":[round(chosen[i],3) for i in range(5)]}
    (dest/"registration.json").write_text(json.dumps(result,indent=2)+"\n")
    return result

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("pdf",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    print(json.dumps(measure(fitz.open(args.pdf),args.output),indent=2))
