"""Print a top view of each fold bay in two synchronized closure states."""
from plates import BLACK, CUT, FOLD, f, label, line, page, rect
from folding import fold_study

PAD = '#1b795a'
PAPER = '#727a77'


def draw_bay(items, scene, bay, centre, top, scale):
    width = len(scene['layers'][0]['rows'][0])*scene['cell_mm']
    depth = bay['separation_mm']
    x0 = centre-width*scale/2
    z0 = top + (39-depth*scale)/2

    def point(x,z):
        return (x0+x*scale,z0+z*scale)

    tab = min(5,scene['cell_mm'])
    items.append(f'<g data-from-layer="{bay["from_layer"]}" data-to-layer="{bay["to_layer"]}">')
    for z in (0,depth):
        items.append(line(*point(0,z),*point(width,z),PAPER,.8))
        for left,right in [(0,tab),(width-tab,width)]:
            items.append(line(*point(left,z),*point(right,z),PAD,1.4))
    for root_x,tip_x in [(0,bay['left_tip_x_mm']), (width,bay['right_tip_x_mm'])]:
        tip=point(tip_x,bay['tip_depth_mm'])
        items.append(line(*point(root_x,0),*tip,FOLD,.55))
        items.append(line(*tip,*point(root_x,depth),FOLD,.55))
        items.append(f'<circle cx="{f(tip[0])}" cy="{f(tip[1])}" r=".85" fill="{FOLD}"/>')
    if bay['clearance_mm']==0:
        x,z=point(width/2,bay['tip_depth_mm'])
        items.append(f'<circle cx="{f(x)}" cy="{f(z)}" r="2" fill="none" stroke="{CUT}" stroke-width=".65"/>')
    items.append('</g>')


def drawing(scene, study=None):
    study=study or fold_study(scene)
    cases=study['cases']
    items=[label(12,13,'FOLD STUDY   /   Top view',5),
           label(12,21,'Each row isolates a span. Both columns use the same scale within that row.'),
           label(12,28,'Green ends: glue tabs. Blue dots: inward valley hinges, seen from the outside. Red ring: contact.'),
           label(12,35,'Front layer is above each span. At flat closure, the two layer edges coincide.')]
    for column,(x,case) in enumerate(zip((12,112),cases)):
        name='SELECTED OPENING' if column==0 else 'CLOSURE LIMIT'
        items.append(label(x,45,name,3.8))
        items.append(label(x,51,f'Request {case["requested_fraction"]:.1%}  /  reached {case["achieved_fraction"]:.1%}',3))
        items.append(label(x,57,f'Book depth {case["total_depth_mm"]:.2f} mm',3))
        if case['contact_limited']:
            items.append(label(x,63,'Stopped at first contact',3,CUT))
    for i,layer in enumerate(scene['layers'][1:]):
        y=70+i*66
        items.append(line(12,y,204,y,'#ccd3cf',.3))
        items.append(label(12,y+6,f'L{i+1:02d} to L{i+2:02d}   /   full span {f(layer["gap_before_mm"])} mm',3.1))
        max_depth=max(case['spans'][i]['separation_mm'] for case in cases)
        scale=min(84/study['sheet_width_mm'],37/max(max_depth,.001))
        for x,case in zip((12,112),cases):
            bay=case['spans'][i]
            draw_bay(items,scene,bay,x+43,y+9,scale)
            items.append(label(x,y+53,f'Tip gap {bay["clearance_mm"]:.2f} mm',3.3,
                               CUT if bay['clearance_mm']==0 else BLACK))
            items.append(label(x,y+60,f'Layer separation {bay["separation_mm"]:.2f} mm',2.8))
    footer=75+66*(len(scene['layers'])-1)
    items+= [label(12,footer,'Tabs attach inside both side margins. Glue L01 on the rear face, later tabs on the front face.'),
             label(12,footer+7,'Fold the middle of each free span toward the centre. Return tabs fold back onto themselves.'),
             label(12,footer+14,'Assumes rigid half-spans and zero thickness. The study is a scaled diagram, not a cutting sheet.')]
    return page(216,footer+22,items,'Inward fold clearance study')
