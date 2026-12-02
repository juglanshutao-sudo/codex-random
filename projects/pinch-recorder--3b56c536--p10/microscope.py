"""Model signed radial land on every simultaneous pair of sample-held intervals."""
import math
from fractions import Fraction
from html import escape


def select_pair(pairs, cfg, frames, rate, at, neighbor):
    if at is None:
        if neighbor != 'auto':
            raise ValueError('--neighbor requires --inspect-at')
        return min(pairs, key=lambda row: row['fixed_land_um'], default=None), None
    if not 0 <= at < Fraction(frames, rate):
        raise ValueError('--inspect-at must fall within the recorded passage')
    position = at * cfg.rpm / 60
    turn = int(position)
    phase = position - turn
    sector = int(phase * cfg.sectors)
    directions = ('previous','next') if neighbor == 'auto' else (neighbor,)
    for direction in directions:
        other = turn + (1 if direction == 'next' else -1)
        if other < 0 or (other+phase)*60/cfg.rpm >= Fraction(frames,rate):
            continue
        outer = min(turn,other)
        for pair in pairs:
            if pair['outer_turn'] == outer and pair['sector'] == sector:
                return pair, dict(source_time_s=float(at),source_turn=turn,direction=direction,phase=float(phase))
    raise ValueError('no recorded neighboring turn at this source phase and direction')


def inspect(pcm, rate, full_scale, cfg, report, pairs, at=None, neighbor='auto'):
    pair, cue = select_pair(pairs,cfg,len(pcm),rate,at,neighbor)
    if pair is None:
        return None,{}
    k, j = pair['outer_turn'],pair['sector']
    stride = Fraction(60*rate,1)/cfg.rpm
    z0 = (k+Fraction(j,cfg.sectors))*stride
    z1 = min((k+Fraction(j+1,cfg.sectors))*stride,len(pcm)-stride)
    # Integer ticks represent both PCM clocks, including fractional inter-turn offsets.
    unit=math.lcm(z0.denominator,z1.denominator,stride.denominator)
    left, right, offset=[int(z*unit) for z in (z0,z1,stride)]
    span=right-left
    size=480
    plots={name:[[math.inf,-math.inf] for _ in range(size)] for name in report['layouts']}
    metrics={name:{'minimum_signed_land_um':math.inf,'certified_land_um':pair[name+'_land_um']}
             for name in report['layouts']}
    p0,p1=pair['phase_start'],pair['phase_end']
    t=left
    chunks=0
    while t < right:
        a=t//unit
        b=(t+offset)//unit
        end=min(right,(a+1)*unit,(b+1)*unit-offset)
        start_x=(t-left)/span
        end_x=(end-left)/span
        signed=cfg.scale*(pcm[a]-pcm[b])/full_scale-2*cfg.half_width
        for name,layout in report['layouts'].items():
            d0,d1=layout['pitches_um'][k:k+2]
            def land(x):
                return d0+(d1-d0)*(p0+x*(p1-p0))+signed
            low,high=land(start_x),land(end_x)
            state=metrics[name]
            if min(low,high)<state['minimum_signed_land_um']:
                state.update(minimum_signed_land_um=min(low,high),outer_frame=a,inner_frame=b,
                             phase=p0+(start_x if low<=high else end_x)*(p1-p0),
                             edge='included_start' if low<=high else 'left_limit_at_end')
            # Each plot column keeps both extremes, including a partial interval at an edge.
            first=(t-left)*size//span
            last=((end-left)*size-1)//span
            for c in range(first,last+1):
                aa=land(max(start_x,c/size));bb=land(min(end_x,(c+1)/size))
                cell=plots[name][c]
                cell[0]=min(cell[0],aa,bb);cell[1]=max(cell[1],aa,bb)
        t=end
        chunks+=1
    for state in metrics.values():
        state['clearance_margin_over_bound_um']=state['minimum_signed_land_um']-state['certified_land_um']
    s=dict(selection='source_time' if cue else 'minimum_fixed_bound',cue=cue,
           outer_turn=k,inner_turn=k+1,sector=j,phase_start=p0,phase_end=p1,
           outer_start_s=pair['outer_start_s'],outer_end_s=pair['outer_end_s'],
           inner_start_s=pair['inner_start_s'],inner_end_s=pair['inner_end_s'],
           simultaneous_frame_intervals=chunks,layouts=metrics)
    return s,plots


def render_scope(report, cfg, scope, plots):
    bg,ink,grey,red,green='#f4f1e7','#202c27','#53635a','#ad3e27','#227562'
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="180mm" viewBox="0 0 1200 720" role="img" aria-labelledby="t d">',
         '<title id="t">Pinch Recorder — signed land microscope</title>',
         '<desc id="d">Two radial clearance traces for simultaneous signed PCM on adjacent turns. Shared axes compare instantaneous land, certified sector bounds and target.</desc>',
         f'<rect width="1200" height="720" fill="{bg}"/>']
    def tx(x,y,value,size=14,color=ink,font="sans-serif",attrs=''):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="{font}" font-size="{size}" {attrs}>{escape(str(value))}</text>')
    def line(x,y,x2,y2,color,width=1,dash=''):
        out.append(f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>')
    tx(44,42,'PINCH RECORDER    /    MICROSCOPE',13,grey,attrs='font-weight="bold" letter-spacing="2"')
    tx(1156,42,report['source'][:44],16,grey,'serif','text-anchor="end"')
    line(44,58,1156,58,ink)
    tx(42,122,"Signed land",63,ink,'serif','font-style="italic"')
    if not scope:
        tx(45,195,"The recording ends before a neighboring turn reaches the same phase.",21)
        return '\n'.join(out+['</svg>'])
    s=scope; cue=s['cue']; phase0=s['phase_start'];phase1=s['phase_end']
    subtitle=(f"Source cue {cue['source_time_s']:.4f} s · {cue['direction']} neighboring turn"
              if cue else "Selected by lowest fixed-pitch sector bound")
    tx(46,153,subtitle,19)
    tx(1155,115,f"Turns {s['outer_turn']+1} / {s['inner_turn']+1}",31,ink,'serif','text-anchor="end"')
    tx(1155,147,f"{phase0*360:.3f}–{phase1*360:.3f}°   •   {s['simultaneous_frame_intervals']} frame intervals",15,grey,'monospace','text-anchor="end"')
    line(44,179,1156,179,ink,1.5)
    left,right=80,835
    all_values=[v for row in plots.values() for c in row for v in c]+[0,cfg.target]+[g['certified_land_um'] for g in s['layouts'].values()]
    low,high=min(all_values),max(all_values)
    pad=max((high-low)*.1,1)
    low-=pad;high+=pad
    for (name,data),top in zip(plots.items(),(234,448)):
        bot=top+148
        def y(v):
            return bot-(v-low)/(high-low)*(bot-top)
        g=s['layouts'][name]
        tx(46,top-19,name.upper()+' PITCH',13,grey,attrs='font-weight="bold" letter-spacing="2"')
        for v,txt in [(high-pad,'max'),(0,'0')]:
            line(left,y(v),right,y(v),'#c3c6b8',.8)
            tx(left-6,y(v)+4,f"{v:.0f}",11,grey,'monospace','text-anchor="end"')
        # The filled span is the exact range in each display column.
        xs=[left+(i+.5)*(right-left)/len(data) for i in range(len(data))]
        points=list(zip(xs,(y(c[1]) for c in data)))+list(zip(reversed(xs),(y(c[0]) for c in reversed(data))))
        outline=' '.join(f'{x:.2f},{z:.2f}' for x,z in points)
        out.append(f'<polygon points="{outline}" stroke="{ink}" stroke-width=".85" fill="#8eaa98"/>')
        line(left,y(cfg.target),right,y(cfg.target),green,1.2,'5 4')
        line(left,y(g['certified_land_um']),right,y(g['certified_land_um']),red,1.2,'2 3')
        if cue:
            xx=left+(right-left)*(cue['phase']-phase0)/(phase1-phase0)
            line(xx,top,xx,bot,grey,1,'4 4')
        tx(872,top+7,"PCM minimum",14,grey)
        tx(871,top+49,f"{g['minimum_signed_land_um']:+.2f} µm",35,ink,'serif')
        tx(872,top+83,f"Sector bound   {g['certified_land_um']:+.2f} µm",16,red)
        tx(872,top+111,f"Difference   {g['clearance_margin_over_bound_um']:.2f} µm",16,grey)
        for f in (0,.5,1):
            xx=left+(right-left)*f
            tx(xx,bot+15,f"{(phase0+(phase1-phase0)*f)*360:.2f}°",12,grey,'monospace','text-anchor="middle"')
    line(46,640,1156,640,ink)
    tx(46,665,f"Outer window  {s['outer_start_s']:.6f}–{s['outer_end_s']:.6f} s     ·     Inner window  {s['inner_start_s']:.6f}–{s['inner_end_s']:.6f} s",16)
    tx(46,694,f"Ink shows the signed PCM land range within each display column. The dashed green line is the {cfg.target:g} µm target. All distances are radial.",14,grey)
    return '\n'.join(out+['</svg>'])
