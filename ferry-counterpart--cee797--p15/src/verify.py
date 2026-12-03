"""Independent reconstruction. Reads released PDFs/CSV only, never scene or build."""
from pathlib import Path
import csv,json,hashlib,io,sys,argparse
from collections import Counter
import numpy as np
from PIL import Image,ImageDraw
import fitz
from scipy import ndimage as ndi
OUT=Path('edition'); E=Path('evidence')
kit=fitz.open(OUT/'print-kit.pdf');art=fitz.open(OUT/'diptych.pdf')
mm=72/25.4; px=10
assert len(kit)==6 and len(art)==1
assert all(abs(p.rect.width/mm-210)<.01 and abs(p.rect.height/mm-297)<.01 for p in kit)
def stocks(doc,n):
    p=doc[n];out=[]
    for im in p.get_images(full=True):
        if im[2:4]!=(1520,1780):continue
        rect=p.get_image_rects(im[0])[0]
        a=np.array(Image.open(io.BytesIO(doc.extract_image(im[0])['image'])).convert('RGB'))
        assert abs(rect.width/mm-152)<.01 and abs(rect.height/mm-178)<.01
        out.append((rect.x0/mm,rect.y0/mm,a))
    return sorted(out,key=lambda r:r[0])
images={}
for k,n in [('A',0),('B',1)]:
    x,y,a=stocks(kit,n)[0];assert abs(x-29)<.001 and abs(y-51)<.001
    images[k]=a
    assert np.array_equal(a,np.array(Image.open(OUT/f'paper-{k}.png')))
ox,oy=29,51
def pos(q):return np.array([q.x/mm-ox,q.y/mm-oy])
def read_lines(page):
    lines=[];quads=0;scale=[]
    for shape in page.get_drawings():
        its=shape['items']
        if len(its)>10 and all(it[0]=='l' for it in its):
            q=[pos(its[0][1])]+[pos(it[2]) for it in its]
            lines.append(np.array(q))
        elif its[0][0]=='qu':quads+=1
        elif its[0][0]=='l':
            a,b=pos(its[0][1]),pos(its[0][2])
            if a[1]>220 and abs(b[0]-a[0])>40:scale.append(abs(b[0]-a[0]))
    assert len(lines)==6 and quads==1 and len(scale)==1 and abs(scale[0]-50)<.001
    return lines,scale[0]
lines,ruler=read_lines(kit[2])
for n in [3,4]:
    maplines,_=read_lines(kit[n]);assert all(np.allclose(a,b) for a,b in zip(maplines,lines))
# A crossing or a missed region produces a missing seed or additional component.
edges=set()
for pts in lines:
    for a,b in zip(pts,pts[1:]):
        ab=tuple(sorted((tuple(np.round(a,3)),tuple(np.round(b,3)))))
        if ab[0]==ab[1]:continue
        assert ab not in edges
        edges.add(ab)
mask=Image.new('L',(1520,1780),0);d=ImageDraw.Draw(mask)
for pts in lines:d.line([tuple(p) for p in np.rint(pts*10).astype(int)],fill=255,width=3)
walls=np.asarray(mask)>0; ids,n=ndi.label(~walls);assert n==7,n
rows=list(csv.DictReader(open(OUT/'allocation.csv')))
out=np.zeros(ids.shape,dtype='uint8');used=set()
for row in rows:
    idx=int(row['part']);cx,cy=[round(float(row[f'seed_{k}_mm'])*px) for k in 'xy']
    conn=ids[cy,cx];assert conn and conn not in used;used.add(conn);out[ids==conn]=idx
    assert sorted([row['morning'],row['evening']])==['A','B']
nearest=ndi.distance_transform_edt(out==0,return_distances=False,return_indices=True)
out=out[tuple(nearest)]
def bw(i):return out==i
def clearance(a,b):
    def vertices_to_segments(v,segments):
        start,end=segments[:-1],segments[1:]
        vector=end-start;q=np.sum(vector**2,axis=1);q[q==0]=1
        delta=v[:,None,:]-start
        t=np.clip((delta*vector).sum(axis=2)/q,0,1)
        return np.sqrt(((delta-t[:,:,None]*vector)**2).sum(axis=2)).min()
    return round(float(min(vertices_to_segments(a,b),vertices_to_segments(b,a))),3)
gaps={'ridge_to_shore':clearance(lines[0],lines[1]),'shore_to_tide':clearance(lines[1],lines[2]),'disc_to_ridge':clearance(lines[5],lines[0]),'window_to_hull':clearance(lines[4],lines[3])}
assert min(gaps.values())>2
# Ignore a 0.2 mm halo only for the exact source-pixel test; report full error too.
safe=~ndi.binary_dilation(walls,iterations=2)
result={};thumbs=[];wrong_hull={}
for k,(_,_,truth) in zip(['morning','evening'],stocks(art,0)):
    isA=np.isin(out,[int(r['part']) for r in rows if r[k]=='A'])
    recon=np.where(isA[:,:,None],images['A'],images['B'])
    err=np.any(recon!=truth,axis=2)
    assert not np.any(err & safe)
    assert err.mean()<.004
    # Deliberately swap the two hulls while keeping every contour unchanged.
    other=np.where(isA[:,:,None],images['B'],images['A'])
    wrong=np.where(bw(6)[:,:,None],other,recon)
    hull_pixels=safe&bw(6);hit=np.any(wrong!=truth,axis=2)&hull_pixels
    wrong_hull[k]={'tested':int(hull_pixels.sum()),'rejected_pixels':int(hit.sum())}
    assert hit.sum()>=hull_pixels.sum()*.999
    thumbs.append(Image.fromarray(recon).resize((304,356),Image.Resampling.LANCZOS))
    def light(rgb):
        a=rgb/255;return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)@np.array([.2126,.7152,.0722])
    lums=light(truth); areas={str(i):round(float(np.mean(lums[bw(i)])),4) for i in [4,5,6]}
    a,b=areas['5'],areas['6']
    result[k]={'all_pixel_mismatches':int(err.sum()),'total_pixels':int(err.size),'interior_pixel_mismatches':int((err&safe).sum()),'interior_pixels':int(safe.sum()),'shore_tide_hull_mean_relative_luminance':areas,'hull_water_ratio':round((max(a,b)+.05)/(min(a,b)+.05),3)}
contact=Image.new('RGB',(624,356),'#f6f0e4');contact.paste(thumbs[0]);contact.paste(thumbs[1],(320,0));contact.save(E/'reassembled.png')
counts={}
for kerf in [.2,.6,1.2,2.4,5.0,8.0]:
    radius=kerf/2;yy,xx=np.ogrid[-int(np.ceil(radius*px)):int(np.ceil(radius*px))+1,-int(np.ceil(radius*px)):int(np.ceil(radius*px))+1]
    struct=xx**2+yy**2<=(radius*px)**2
    counts[str(kerf)]=[int(ndi.label(ndi.binary_erosion(bw(i),structure=struct))[1]) for i in range(1,8)]
assert all(v==1 for v in counts['0.6'])
data={'wrong_hull_regression':wrong_hull,'pdf_pages':{'kit':len(kit),'art':len(art)},'ruler_mm':round(ruler,5),'knife_component_count':n,'sheet_registration_mm':[29,51,152,178],'unique_positive_length_segments':len(edges),'cut_paths':len(lines),'trim_paths':1,'min_interboundary_mm':gaps,'material_count':14,'reconstruction':result,'remaining_piece_component_counts_by_kerf_mm':counts,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.iterdir()) if p.is_file()}}
args=argparse.ArgumentParser();args.add_argument('--out',type=Path,default=E/'v3-verification.json');output=args.parse_args().out
output.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n');print(json.dumps({k:v for k,v in data.items() if k!='sha256'},indent=2))
