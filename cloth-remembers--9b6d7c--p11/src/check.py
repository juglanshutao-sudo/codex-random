"""Re-open the exported vector plates and the final JPEGs for independent measurements."""
import argparse
import csv
from pathlib import Path

import fitz
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, map_coordinates

from geometry import load

UNIT=72/25.4
PPM=8


def masks(page,size):
    pix=page.get_pixmap(matrix=fitz.Matrix(PPM/UNIT,PPM/UNIT),alpha=False)
    img=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3)
    x,y=np.rint((np.array([210,297])-size)/2*PPM).astype(int)
    w,h=np.rint(np.asarray(size)*PPM).astype(int)
    r,g,b=img[y:y+h,x:x+w].astype('int16').transpose(2,0,1)
    return (g-r>7)&(g-b>4), (r-g>3)&(g-b>5)


def meter(page,lid):
    lines=[np.array([list(s[1]),list(s[2])])/UNIT for path in page.get_drawings()
           for s in path['items'] if s[0]=='l']
    matches=[q for q in lines if abs(q[:,1]-275).max()<.01 and abs(q[0,0]-15)<.01]
    ruler=float(np.linalg.norm(matches[0][1]-matches[0][0]))
    assert abs(ruler-50)<.01
    errors=[]
    for x,y in [(14,68),(190,73),(18,234)]:
        target=np.array([210-x if lid else x,y])
        for delta in [[4,0],[0,4]]:
            err=min(np.linalg.norm(q.mean(axis=0)-target) for q in lines
                    if np.linalg.norm(abs(q[1]-q[0])-delta)<.01)
            errors.append(err)
    assert max(errors)<.02
    return ruler,max(errors)


def widths(page,strokes,size,lid):
    """Intersect each printed polygon with an independent normal at its midpoint."""
    paths=[path for path in page.get_drawings() if path['fill'] is not None]
    assert len(paths)==len(strokes)
    origin=(np.array([210,297])-size)/2
    result=[]
    for path,stroke in zip(paths,strokes):
        idx=len(stroke.points)//2
        centre=stroke.points[idx]
        tangent=stroke.points[idx+1]-stroke.points[idx-1]
        tangent=tangent/np.linalg.norm(tangent)
        normal=np.array([-tangent[1],tangent[0]])
        intersections=[]
        for part in path['items']:
            if part[0]!='l':
                continue
            segment=np.array([list(part[1]),list(part[2])])/UNIT
            if lid:
                segment[:,0]=210-segment[:,0]
            local=segment-origin-centre
            along=local@tangent
            if (along[0]<0)==(along[1]<0):
                continue
            across=local@normal
            intersections.append(across[0]-along[0]*(across[1]-across[0])/(along[1]-along[0]))
        low=max(x for x in intersections if x<0)
        high=min(x for x in intersections if x>0)
        result.append(high-low)
    return result


def write_csv(path,header,rows):
    with path.open('w') as f:
        writer=csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def inspect_files(source,size,paper,out):
    works,design_gap=load(source,size,paper)
    report=out/'evidence'
    fit_rows=[]
    light_rows=[]
    width_rows=[]
    overview=Image.new('RGB',(840,596),'#d1d0c5')
    for work_index,(item,strokes,_,_) in enumerate(works):
        idx=item['id']
        with fitz.open(out/'plates'/f'{idx}-pair.pdf') as pdf:
            assert len(pdf)==2
            pages=[pdf[0],pdf[1]]
            measurements=[meter(p,bool(i)) for i,p in enumerate(pages)]
            for pi,page in enumerate(pages):
                assert np.allclose([page.rect.width/UNIT,page.rect.height/UNIT],[210,297],atol=.002)
                sample=page.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False)
                thumb=Image.frombytes('RGB',(sample.width,sample.height),sample.samples)
                thumb.thumbnail((204,291))
                overview.paste(thumb,((work_index%2*2+pi)*210+3,work_index//2*298+3))
            aw,bw=[widths(p,strokes,size,bool(i)) for i,p in enumerate(pages)]
            for stroke,a,b in zip(strokes,aw,bw):
                ridge,socket=(a,b) if stroke.sign>0 else (b,a)
                gap=(socket-ridge)/2
                assert abs(stroke.width-ridge)<.008 and abs(design_gap-gap)<.008
                width_rows.append([idx,stroke.name,round(ridge,4),round(socket,4),round(gap,4)])
            first,second=[masks(p,size) for p in pages]
            for k,(face,male,hole) in enumerate([('bed',first[0],second[1]),('lid',second[0],first[1])]):
                flipped=hole[:,::-1]
                miss=np.count_nonzero(male&~flipped)
                wrong=np.count_nonzero(male&~hole)
                edge=distance_transform_edt(flipped)[male]/PPM
                assert miss==0 and wrong>.12*male.sum() and edge.min()>=.12, (idx,face,miss,wrong,edge.min())
                ruler,register=measurements[k]
                fit_rows.append([idx,face,round(ruler,4),round(register,5),male.sum(),miss,
                                wrong,round(float(edge.min()),3),round(float(np.median(edge)),3)])
        if idx=='04':
            continue
        for name in ['proof','west','east','north','south']:
            folder='art' if name=='proof' else 'light'
            with Image.open(out/folder/f'{idx}-{name}.jpg') as im:
                im.load()
                assert im.size==tuple(np.rint(np.asarray(size)*(12 if name=='proof' else 6)).astype(int))
        for target in ['left-lip','left-inner']:
            stroke=next(s for s in strokes if s.name==target)
            mid=len(stroke.points)//2
            delta=stroke.points[mid+1]-stroke.points[mid-1]
            normal=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
            p=stroke.points[mid]
            samples=np.array([p-normal*stroke.width*.27,p+normal*stroke.width*.27])
            directions=['west','east'] if abs(normal[0])>abs(normal[1]) else ['north','south']
            contrasts=[]
            for name in directions:
                with Image.open(out/'light'/f'{idx}-{name}.jpg') as im:
                    grayscale=np.array(im.convert('L')).astype(float)
                readings=map_coordinates(grayscale,(samples[:,::-1]*6).T,order=1)
                contrasts.append(np.diff(readings)[0])
                light_rows.append([idx,target,stroke.sign,name,*np.round(samples.flatten(),3),
                                  *np.round(readings,2),round(contrasts[-1],2)])
            assert contrasts[0]*contrasts[1]<0 and min(map(abs,contrasts))>12
    overview.save(report/'opened-plates.jpg',quality=87)
    write_csv(report/'pdf-fit.csv',['id','raised_on','pdf_ruler_mm','registration_max_error_mm',
              'raised_pixels','outside_after_flip','outside_without_flip','least_interior_mm','median_interior_mm'],fit_rows)
    write_csv(report/'opposite-light.csv',['id','stroke','sign','source','x1','y1','x2','y2','gray1','gray2','delta'],light_rows)
    write_csv(report/'printed-widths.csv',['id','stroke','ridge_mm','socket_mm','per_edge_mm'],width_rows)
    print(f'{len(fit_rows)} PDF mask pairs, {len(light_rows)} light readings, 3 master prints opened.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,default=Path('input/nights.json'))
    cli.add_argument('--out',type=Path,default=Path('.'))
    cli.add_argument('--size',type=float,nargs=2,default=[168,128])
    cli.add_argument('--paper',type=float,default=.20)
    args=cli.parse_args()
    inspect_files(args.source,args.size,args.paper,args.out)
