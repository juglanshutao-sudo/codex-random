"""Sweep and replay subtexel alignments of the original 24-pixel Keel field."""
import argparse
import json
from pathlib import Path
import numpy as np
from experiment import table
from shape import Shape
from sampling import viewport,grid_axis,sample,encode,bilinear,write_asset,read_asset

SIZE, BAND, STEPS = 24, 6, 8
CENTER = (74.,16.)
HOLE_WINDOW = (71.5,13.5,76.5,18.5)
TIP_WINDOW = (45.,65.,59.,102.)


def clipped_axes(view,window):
    x0,y0,x1,y1 = window
    xs,ys = grid_axis(view,SIZE),grid_axis(view,SIZE,True)
    return np.r_[x0,xs[(xs>x0)&(xs<x1)],x1],np.sort(np.r_[y0,ys[(ys>y0)&(ys<y1)],y1])


def tip_retreat(tex,view):
    # For fixed y the maximum over a cell lies at the left or right edge.
    # Along each vertical edge SDF is affine, so its highest zero is linear.
    x,y = clipped_axes(view,TIP_WINDOW)
    z = bilinear(tex,view,BAND,x[None,:],y[:,None])
    if z[-1].max()>=0 or z[0].max()<0:
        raise ValueError("tip not bracketed by the measurement window")
    lo,col = np.where((z[:-1]>=0)&(z[1:]<0))
    if not len(col):
        raise ValueError("tip crossing absent")
    t = z[lo,col]/(z[lo,col]-z[lo+1,col])
    top = np.max(y[lo]+t*(y[lo+1]-y[lo]))
    return float(96-top)


def rendered_phase(shape, ix, iy):
    base = viewport(shape,7)
    pitch = base[2]/SIZE
    view = [base[0]+pitch*ix/STEPS,base[1]+pitch*iy/STEPS,base[2]]
    return encode(sample(shape,view,SIZE),BAND),view


def measure(tex,view,ix,iy):
    center = float(bilinear(tex,view,BAND,*CENTER))
    x,y = clipped_axes(view,HOLE_WINDOW)
    z = bilinear(tex,view,BAND,x[None,:],y[:,None])
    j,i = np.unravel_index(z.argmin(),z.shape)
    return dict(ix=ix,iy=iy,phase_x=ix/STEPS,phase_y=iy/STEPS,
                xmin=view[0],ymin=view[1],center_decode=center,
                center_open=center<0,window_min=float(z[j,i]),window_open=bool(z[j,i]<0),
                minimum_at_x=float(x[i]),minimum_at_y=float(y[j]),tip_retreat=tip_retreat(tex,view))


def centroid(tex,view):
    x0,y0,x1,y1 = HOLE_WINDOW
    n = 512
    dx=(x1-x0)/n
    xs=x0+(np.arange(n)+.5)*dx
    ys=y0+(np.arange(n)+.5)*(y1-y0)/n
    j,i=np.where(bilinear(tex,view,BAND,xs[None,:],ys[:,None])<0)
    if not len(i):
        return None
    cx,cy=float(xs[i].mean()),float(ys[j].mean())
    return dict(centroid_x=cx,centroid_y=cy,offset_world=float(np.hypot(cx-CENTER[0],cy-CENTER[1])),
                area_world2=len(i)*dx*(y1-y0)/n,window_samples_per_axis=n)


def save_case(out,shape,tex,view,row):
    write_asset(out,shape,view,BAND,tex)
    decoded,v,b=read_asset(out/'field.json')
    assert b==BAND
    result=measure(decoded,v,row['ix'],row['iy'])
    assert result==row
    result['window_negative_region']=centroid(decoded,v)
    (out/'measurements.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def run(shape,out,evidence):
    rows=[]
    fields={}
    for iy in range(STEPS):
        for ix in range(STEPS):
            tex,view=rendered_phase(shape,ix,iy)
            rows.append(measure(tex,view,ix,iy))
            fields[ix,iy]=tex,view
    table(evidence/'phase-sweep.csv',rows)
    best=min(r['tip_retreat'] for r in rows)
    worst=max(r['tip_retreat'] for r in rows)
    keep=min(rows,key=lambda r:r['center_decode'])
    lost=max(rows,key=lambda r:r['window_min'])
    cases={}
    for name,row in [('origin',rows[0]),('open',keep),('sealed',lost)]:
        tex,view=fields[row['ix'],row['iy']]
        cases[name]=save_case(out/name,shape,tex,view,row)
    def ties(value):
        return [[r['ix'],r['iy']] for r in rows if abs(r['tip_retreat']-value)<1e-9]
    nopen=sum(r['center_open'] for r in rows)
    nwindow=sum(r['window_open'] for r in rows)
    result=dict(texture_size=SIZE,half_range=BAND,viewport_span=viewport(shape,7)[2],
                phase_divisions_per_axis=STEPS,phase_indices='(ix,iy), right and up in eighths of one texel',
                phase_count=len(rows),center_open_count=nopen,center_filled_count=len(rows)-nopen,
                window_open_count=nwindow,window_filled_count=len(rows)-nwindow,
                tip_best=best,tip_best_indices=ties(best),tip_worst=worst,tip_worst_indices=ties(worst),
                cases=cases)
    (evidence/'phase-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',nargs=2,metavar=('IX','IY'),type=int)
    parser.add_argument('--out',type=Path,default=Path('demo/phases'))
    args=parser.parse_args()
    shape=Shape(json.loads(Path('examples/keel.json').read_text()))
    if args.replay is None:
        result=run(shape,args.out,Path('evidence'))
    else:
        ix,iy=args.replay
        if not (0<=ix<STEPS and 0<=iy<STEPS):
            parser.error('phase indices must be in 0..7')
        tex,view=rendered_phase(shape,ix,iy)
        result=save_case(args.out,shape,tex,view,measure(tex,view,ix,iy))
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
