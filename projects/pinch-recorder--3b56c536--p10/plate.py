"""Compose the scaled SVG proof. Every annular band uses a measured source envelope."""
import math
from html import escape

BG, INK, SOFT, RULE = "#f4f1e7", "#202c27", "#53635a", "#b8beb0"
RED, GREEN, LIGHT = "#ad3e27", "#227562", "#c2d7c6"

def n(v):
    return f"{v:.2f}"

def render(report, bins, pairs, cfg):
    shapes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="320mm" height="243mm" viewBox="0 0 1280 972" role="img" aria-labelledby="title desc">',
              '<title id="title">Pinch Recorder — radial spacing proof</title>',
              '<desc id="desc">Two scaled radial envelopes from one mono recording, with neighboring-turn comparisons, selected sector details, and time-aligned pitch choices.</desc>',
              f'<rect width="1280" height="972" fill="{BG}"/>']
    def tx(x,y,s,size=15,fill=INK,font="sans-serif",attrs=''):
        shapes.append(f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" {attrs}>{escape(str(s))}</text>')
    def label(x,y,s,color=SOFT):
        tx(x,y,s,12,color,'sans-serif','font-weight="bold" letter-spacing="1.65"')
    def line(x1,y1,x2,y2,color=RULE,w=1,attrs=''):
        shapes.append(f'<line x1="{n(x1)}" y1="{n(y1)}" x2="{n(x2)}" y2="{n(y2)}" stroke="{color}" stroke-width="{w}" {attrs}/>')
    def rect(x,y,w,h,fill):
        shapes.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"/>')
    def path(pts,clr,fill="none",width=1,close=False):
        d="M"+" ".join(n(x)+","+n(y) for x,y in pts) + ("Z" if close else "")
        shapes.append(f'<path d="{d}" stroke="{clr}" fill="{fill}" stroke-width="{width}" stroke-linejoin="round"/>')
    def point(cx,cy,r,f):
        return (cx+r*math.sin(math.tau*f),cy-r*math.cos(math.tau*f))
    def formatted(value):
        return "—" if value is None else f"{value:+.1f}".replace("-","−")
    label(48,44,"RADIAL STUDIES   /   AUDIO GEOMETRY")
    tx(1232,44,"MODEL PROOF     •     µm",13,SOFT,'monospace','text-anchor="end"')
    line(48,60,1232,60,INK,1)
    tx(44,131,"Pinch Recorder",73,INK,'serif','font-style="italic"')
    tx(50,162,"Lateral envelope study from a mono PCM recording",20)
    tx(1230,117,report['source'][:42],23,INK,'serif','text-anchor="end"')
    tx(1230,146,f"{report['duration_s']:.2f} s    /    {float(cfg.rpm):g} RPM    /    {cfg.sectors} sectors per turn",14,SOFT,'monospace','text-anchor="end"')
    line(48,186,1232,186,INK,1.5)
    label(48,215,"EQUAL-SCALE RADIAL PROOFS")
    label(902,215,"CLOSEST FIXED SECTOR")
    line(870,205,870,648)
    closest=min(pairs,key=lambda q:q['fixed_land_um'],default=None)
    entries = [[] for _ in report['layouts']['fixed']['pitches_um']]
    for b in bins:
        entries[b['turn']].append(b)
    for name,cx in [('fixed',247),('adaptive',652)]:
        g=report['layouts'][name]
        cy=429
        max_half = max(x['half_um'] for x in bins)
        s=167/(cfg.outer+max_half)
        for bset,rad,pitch in zip(entries,g['start_radii_um'],g['pitches_um']):
            outer,inner=[],[]
            for b in bset:
                steps=max(1,math.ceil((b['end']-b['start'])*200))
                for i in range(steps+1):
                    frac=b['start']+(b['end']-b['start'])*i/steps
                    r=rad-frac*pitch
                    outer.append(point(cx,cy,s*(r+b['half_um']),frac))
                    inner.append(point(cx,cy,s*max(0,r-b['half_um']),frac))
            path(outer+list(reversed(inner)),'none',INK,0,True)
        # Each highlighted interval indexes a pair below target; mark on its outer turn.
        for q in pairs:
            if q[name+'_land_um'] >= cfg.target-1e-8:
                continue
            k=q['outer_turn']
            fs=[q['phase_start']+(q['phase_end']-q['phase_start'])*i/8 for i in range(9)]
            pts=[point(cx,cy,s*(g['start_radii_um'][k]-f*g['pitches_um'][k]),f) for f in fs]
            path(pts,RED,width=2.2)
        for j in range(24):
            f=j/24
            a=point(cx,cy,174,f)
            z=point(cx,cy,180 if j%6==0 else 177,f)
            line(*a,*z,SOFT,1)
        tx(cx,249,name.upper()+" PITCH",14,INK,'sans-serif','text-anchor="middle" font-weight="bold" letter-spacing="2"')
        tx(cx,625,f"{g['used_um']/1000:.3f} mm of radial travel",19,INK,'serif','text-anchor="middle"')
    if closest:
        q=closest
        tx(902,260,f"{q['phase_start']*360:.1f}–{q['phase_end']*360:.1f}°",32,INK,'serif')
        tx(902,287,f"Turns {q['outer_turn']+1} and {q['inner_turn']+1}   /   sector {q['sector']+1}",15,SOFT)
        tx(902,310,f"Windows begin at {q['outer_start_s']:.3f} and {q['inner_start_s']:.3f} s",14,SOFT)
        maximum=max(q['fixed_center_min_um'],q['adaptive_center_min_um'])
        hw=q['outer_half_um']; hw2=q['inner_half_um']
        display=285/(hw+maximum+hw2 or 1)
        for y,name in [(353,'fixed'),(481,'adaptive')]:
            gap=q[name+'_land_um']
            color=RED if gap<cfg.target-1e-8 else GREEN
            label(902,y,name.upper(),color)
            tx(1228,y,formatted(gap)+" µm land",17,color,'serif','text-anchor="end"')
            x0=910+hw*display
            x1=x0+q[name+'_center_min_um']*display
            rect(x0-hw*display,y+19,2*hw*display,20,"#78918a")
            rect(x1-hw2*display,y+45,2*hw2*display,20,"#9aac97")
            a,b=x0+hw*display,x1-hw2*display
            for x in (a,b):
                line(x,y+13,x,y+71,color,.9,'stroke-dasharray="2 3"')
            line(a,y+42,b,y+42,color,3)
            for x,dy in [(x0,29),(x1,55)]:
                line(x,y+dy-8,x,y+dy+8,INK,1.1)
        tx(902,602,"Envelope widths on a shared radial axis.",14,SOFT)
        tx(902,624,"Short ticks mark the two centerlines.",14,SOFT)
    else:
        tx(902,272,"No adjacent turns",24,INK,'serif')
        tx(902,303,"The sample spans one turn or less.",15,SOFT)
    line(48,652,1232,652,INK,1.5)
    label(48,682,"PITCH THROUGH THE PASSAGE")
    label(902,682,"CLEARANCE LEDGER")
    x0,x1,y0,y1=49,835,714,862
    fmax=max(cfg.fixed,max(report['layouts']['adaptive']['pitches_um']))*1.12
    def yt(v):
        return y1-(y1-y0)*v/fmax
    for k in range(4):
        line(x0,y0+(y1-y0)*k/3,x1,y0+(y1-y0)*k/3,RULE,.6)
    l=report['layouts']['adaptive']['pitches_um']
    pts=[]
    for k,p in enumerate(l):
        a=x0+(x1-x0)*k/report['turns']
        b=x0+(x1-x0)*min(k+1,report['turns'])/report['turns']
        pts.extend([(a,yt(p)),(b,yt(p))])
    path([(x0,y1)]+pts+[(x1,y1)],'none',LIGHT,0,True)
    path(pts,GREEN,width=2.5)
    line(x0,yt(cfg.fixed),x1,yt(cfg.fixed),INK,1.3,'stroke-dasharray="6 4"')
    for f in (0,.25,.5,.75,1):
        x=x0+(x1-x0)*f
        tx(x,y1+21,f"{report['duration_s']*f:.1f} s",12,SOFT,'monospace','text-anchor="'+('start' if f==0 else 'end' if f==1 else 'middle')+'"')
    line(53,909,77,909,INK,1.5,'stroke-dasharray="5 3"');tx(85,914,f"Fixed {cfg.fixed:g} µm",14)
    line(231,909,257,909,GREEN,3);tx(266,914,"Adaptive pitch",14)
    line(428,909,454,909,RED,3);tx(465,914,"Below target on radial proof",14)
    tx(1091,720,"Fixed",14,SOFT,'sans-serif','text-anchor="end"')
    tx(1228,720,"Adaptive",14,SOFT,'sans-serif','text-anchor="end"')
    for j,(label_text,key) in enumerate([("Min. land · µm","minimum_land_um"),("Below target","deficit_cells"),("Overlap cells","overlap_cells"),("Band excess · µm","band_shortfall_um")]):
        yy=752+j*34
        line(902,yy-22,1231,yy-22)
        tx(902,yy,label_text,14)
        for name,x in [('fixed',1091),('adaptive',1228)]:
            val=report['layouts'][name][key]
            val=formatted(val) if key=='minimum_land_um' else f"{val:.1f}" if key=='band_shortfall_um' else val
            tx(x,yy,val,16,INK,'monospace','text-anchor="end"')
    tx(902,913,f"{cfg.target:g} µm land target  /  {report['paired_cells']} paired cells",14,SOFT)
    line(48,933,1232,933,INK)
    tx(48,956,"Abstract lateral displacement · sample-held PCM · modeled radial land",13,SOFT)
    tx(1231,956,f"Radial budget {cfg.band/1000:g} mm   /   {report['turns']:.3f} revolutions",13,SOFT,'monospace','text-anchor="end"')
    return '\n'.join(shapes+['</svg>'])
