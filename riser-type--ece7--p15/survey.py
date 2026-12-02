"""Sample deposited ink and measure its movement on the first-riser plane."""
import csv
import json
from math import hypot, sqrt

from fontTools.pens.pointInsidePen import PointInsidePen
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen.canvas import Canvas

from geometry import Eye, number, project, visible


AXES = ('x', 'distance', 'height')


def contains(ink, xy):
    pen = PointInsidePen(None, xy, evenOdd=(ink.rule == 'evenodd'))
    methods={'M':pen.moveTo, 'L':pen.lineTo, 'C':pen.curveTo, 'Z':pen.closePath}
    for op, pts in ink.path:
        methods[op](*pts)
    return pen.getResult()


def make_anchors(plates, eye):
    anchors=[]
    missing=[]
    for plate in plates:
        if not plate.inks:
            continue
        x,y,w,h=plate.clip
        count=0
        for row in range(5):
            for col in range(7):
                xy=(x+w*(col+.5)/7, y+h*(row+.5)/5)
                # Reverse paint order: the first containing layer is visible.
                ink=next((ink for ink in reversed(plate.inks) if contains(ink,xy)),None)
                if ink is None:
                    continue
                anchors.append({'riser':plate.face.index,'local_mm':xy,
                                'design_plane_mm':project(plate.face,eye,*xy),'ink':ink.color})
                count+=1
        if not count:
            missing.append(plate.face.index)
    return anchors,missing


def measure(faces, anchors, eye, threshold, missing):
    spans=visible(faces,eye)
    factors=[eye.distance/(eye.distance+f.depth) for f in faces]
    lost=0
    maximum=total=0
    for a in anchors:
        i=a['riser']-1
        x,v=a['local_mm']
        if v>spans[i]+1e-6:
            lost+=1
            continue
        u0,v0=a['design_plane_mm']
        k=factors[i]
        du=eye.x+(x-eye.x)*k-u0
        dv=-(eye.height+(faces[i].top-v-eye.height)*k)-v0
        delta=hypot(du,dv)
        maximum=max(maximum,delta)
        total+=delta**2
    count=len(anchors)-lost
    status='pass' if maximum<=threshold+1e-9 and lost==0 else 'fail'
    if not anchors or missing:
        status='insufficient'
    return {'max_mm':round(maximum,5) if count else None,
            'rms_mm':round(sqrt(total/count),5) if count else None,
            'visible':count,'hidden':lost,'status':status}


def axis_bounds(positions, centre):
    if positions[centre]['status']!='pass':
        return None
    lo=hi=centre
    while lo>0 and positions[lo-1]['status']=='pass':
        lo-=1
    while hi<len(positions)-1 and positions[hi+1]['status']=='pass':
        hi+=1
    return [positions[lo]['offset_mm'],positions[hi]['offset_mm']]


def survey(out, config, faces, plates, eye, witness):
    settings=config.get('view_scan',{})
    if not isinstance(settings,dict) or set(settings)-{'step_mm','tolerance_mm','half_steps'}:
        raise ValueError('view_scan accepts step_mm, tolerance_mm and half_steps')
    step=number(settings.get('step_mm',10),'view_scan.step_mm',0.01)
    tolerance=number(settings.get('tolerance_mm',8),'view_scan.tolerance_mm',0)
    n=settings.get('half_steps',[12,20,12])
    if not isinstance(n,list) or len(n)!=3 or any(type(v)!=int or not 1<=v<=24 for v in n):
        raise ValueError('half_steps: expected three integer radii in grid steps, each 1–24')
    anchors,missing=make_anchors(plates,eye)
    base=[eye.x,eye.distance,eye.height]
    def valid(axis, offset):
        value=base[axis]+offset
        return (0<=value<=faces[0].width if axis==0 else value>=(1 if axis==1 else 0))
    offsets=[[v*step for v in range(-h,h+1) if valid(i,v*step)] for i,h in enumerate(n)]
    def check(dx=0,dd=0,dh=0):
        return measure(faces,anchors,Eye(eye.x+dx,eye.distance+dd,eye.height+dh),tolerance,missing)
    axes={}
    for axis,values in enumerate(offsets):
        samples=[]
        for off in values:
            shift=[0,0,0]
            shift[axis]=off
            samples.append(dict(offset_mm=off,**check(*shift)))
        axes[AXES[axis]]={'sampled_extent_mm':[values[0],values[-1]],
                          'connected_passing_sample_offsets_mm':axis_bounds(samples,values.index(0)),
                          'samples':samples}
    floor=[]
    for dd in offsets[1]:
        for dx in offsets[0]:
            floor.append(dict(dx_mm=dx,ddistance_mm=dd,**check(dx,dd)))
    result={'units':'mm on first-riser plane','threshold_mm':tolerance,'step_mm':step,
            'design_eye_mm':base,'witness_eye_mm':[witness.x,witness.distance,witness.height],
            'witness':measure(faces,anchors,witness,tolerance,missing),'anchors':anchors,
            'unsampled_candidate_risers':missing,'single_axis':axes,'floor_csv':'view-grid.csv',
            'floor_samples':len(floor),'floor_passing':sum(s['status']=='pass' for s in floor)}
    with (out/'view-grid.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(floor[0]))
        writer.writeheader()
        writer.writerows(floor)
    (out/'view-scan.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    field_sheet(out/'standing-guide.pdf',result,floor,offsets)
    return result


def field_sheet(path, result, floor, offsets):
    w,h=landscape(A4)
    c=Canvas(str(path),pagesize=(w,h),invariant=1)
    c.setTitle('Riser Type | Station survey')
    def label(x,y,s,size=11,bold=False,color='#233e3b'):
        c.setFillColor(HexColor(color))
        c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
        c.drawString(x,y,s)
    c.setFillColor(HexColor('#f7f5ed'));c.rect(0,0,w,h,fill=1,stroke=0)
    label(34,h-44,'Standing guide',28,True)
    label(34,h-67,'Riser Type / optical station survey',12)
    eye=result['design_eye_mm']; n=len(result['anchors'])
    label(34,h-97,f'Design eye   x {eye[0]:g}  /  distance {eye[1]:g}  /  height {eye[2]:g} mm',14,True)
    label(34,h-118,f'{n} ink samples; projected error limit {result["threshold_mm"]:g} mm; zero hidden samples required.')
    label(34,h-153,'Floor positions at design eye height',14,True)
    xs,ds=offsets[:2]
    cell=min(12,340/len(xs),297/len(ds))
    x0=55
    y0=133
    palette={'pass':'#14705d','fail':'#cfb29b','insufficient':'#c9c9bd'}
    for s in floor:
        x=x0+xs.index(s['dx_mm'])*cell
        y=y0+ds.index(s['ddistance_mm'])*cell
        c.setFillColor(HexColor(palette[s['status']]))
        c.rect(x,y,cell-.5,cell-.5,fill=1,stroke=0)
        if s['dx_mm']==s['ddistance_mm']==0:
            c.setStrokeColor(HexColor('#202a28'));c.setLineWidth(1)
            c.rect(x-.5,y-.5,cell+.5,cell+.5,fill=0,stroke=1)
    label(x0,y0-19,f'x offset  {xs[0]:+g}  to  {xs[-1]:+g} mm',11)
    label(x0,y0-35,f'Distance offset increases upward, {ds[0]:+g} to {ds[-1]:+g} mm.',10)
    label(418,h-153,'Move one coordinate at a time',14,True)
    for i,(name,axis) in enumerate(result['single_axis'].items()):
        span=axis['connected_passing_sample_offsets_mm']
        bounds='insufficient samples' if span is None else f'{span[0]:+g} to {span[1]:+g} mm'
        label(418,h-183-i*24,f'{name.capitalize():10}   {bounds}',13)
    witness=result['witness']
    label(418,h-290,'Shifted viewpoint',14,True)
    label(418,h-314,' / '.join(f'{v:g}' for v in result['witness_eye_mm'])+' mm (x / distance / height)')
    if witness['visible']:
        label(418,h-337,f'Max error {witness["max_mm"]:.2f} mm   /   RMS {witness["rms_mm"]:.2f} mm')
    label(418,h-360,f'{witness["hidden"]} hidden of {n}    /    {witness["status"].upper()}',11,True)
    label(418,h-401,f'Grid pitch {result["step_mm"]:g} mm. Green points pass.',11)
    label(418,h-421,'Tan points fail. Grey points lack ink samples.',11)
    label(34,55,'Measure x from the left edge and distance in front of R01. Positive height is up.',11)
    label(34,36,'Grid nodes are simulated eye locations. Between-node positions and physical installation are unverified.',10)
    c.showPage()
    c.save()
