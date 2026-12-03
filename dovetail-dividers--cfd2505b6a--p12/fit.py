"""Bound lateral clearances against the measured A datum. All units are mm."""
import math

EPS = 1e-9
BOARDS = ('tail', 'pin')
ENDS = ('tip', 'root')


def number(value, label, lo, hi):
    if type(value) not in (float, int) or not lo <= value <= hi or not math.isfinite(value):
        raise ValueError(f"{label} 须为 {lo} 到 {hi} 之间的有限数")
    return float(value)


def endpoints(value, label):
    if isinstance(value, list):
        value = dict.fromkeys(ENDS, value)
    if not isinstance(value, dict) or set(value) != set(ENDS):
        raise ValueError(label + " 需要 [最少,最多] 或含 tip/root 两端的对象")
    result = []
    for end in ENDS:
        bounds = value[end]
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValueError(f"{label}.{end} 需要两个偏差值")
        low, high = [number(x, label, -10, 10) for x in bounds]
        if low > high:
            raise ValueError(label + " 下界大于上界")
        result.append((low, high))
    return result


def first_violation(tip_margin, root_margin, depth):
    if tip_margin < -EPS:
        return 0.
    if root_margin >= -EPS:
        return None
    return depth * max(0.,tip_margin)/(tip_margin-root_margin)


def report(job, spec):
    required = {'tail','pin','gap_limit','chisel_extra'}
    if not isinstance(spec,dict) or not required <= spec.keys() or spec.keys() - required - {'flanks'}:
        raise ValueError("公差配置需要 tail、pin、gap_limit、chisel_extra，可另给 flanks")
    defaults={b:endpoints(spec[b],b) for b in BOARDS}
    limit=number(spec['gap_limit'],'gap_limit',0,10)
    blade=job['stock']['chisel'] + number(spec['chisel_extra'],'chisel_extra',0,10)
    w,depth=job['stock']['width'],job['stock']['pin_thickness']
    names=[f"T{i}.{side}" for i in range(1,job['selected']['count']+1) for side in ('L','R')]
    overrides=spec.get('flanks',{})
    if not isinstance(overrides,dict) or overrides.keys()-set(names):
        raise ValueError("flanks 须使用当前方案的界面编号，例如 T2.R")
    flanks,events=[],[]
    for idx,name in enumerate(names,1):
        override=overrides.get(name,{})
        if not isinstance(override,dict) or override.keys()-set(BOARDS):
            raise ValueError(f"{name} 仅接受 tail 或 pin 的去料偏差")
        offsets={b:endpoints(override[b],f'{name}.{b}') if b in override else defaults[b] for b in BOARDS}
        contact={'name':name}
        for k,end in enumerate(ENDS):
            x=job[end][idx]
            tail,pin=offsets['tail'][k],offsets['pin'][k]
            sign=1 if name.endswith('.L') else -1
            tail_x=sorted(x+sign*v for v in tail)
            pin_x=sorted(x-sign*v for v in pin)
            contact[end]=dict(nominal_from_a=x,tail_from_a=tail_x,pin_from_a=pin_x,
                    pin_from_b=[w-pin_x[1],w-pin_x[0]],gap=[sum(p) for p in zip(tail,pin)])
        for kind,margins in [('interference',[contact[e]['gap'][0] for e in ENDS]),
                             ('loose',[limit-contact[e]['gap'][1] for e in ENDS])]:
            z=first_violation(*margins,depth)
            if z is not None:
                events.append(dict(flank=name,kind=kind,threshold_depth=z))
        flanks.append(contact)

    slots=[]
    for idx in range(len(names)+1):
        # A/B outer edges are fixed. A removed interval is a pin socket on the
        # tail board at even indices, a tail socket on the pin board at odd ones.
        board=BOARDS[idx%2]
        name=('A 边半针' if idx==0 else 'B 边半针' if idx==len(names)
              else f'T{(idx+1)//2} 尾槽' if idx%2 else f'T{idx//2} 与 T{idx//2+1} 之间针槽')
        slot={'name':name,'board':board}
        for end in ENDS:
            key=board+'_from_a'
            left=flanks[idx-1][end][key] if idx else (0,0)
            right=flanks[idx][end][key] if idx<len(names) else (w,w)
            slot[end]=[right[0]-left[1],right[1]-left[0]]
        slot['worst_tool_margin']=min(slot[e][0] for e in ENDS)-blade
        slots.append(slot)
    # The input intervals assume distinct neighbouring walls on each workpiece.
    for end in ENDS:
        for board in BOARDS:
            bounds=[[0.,0.],*[flank[end][board+'_from_a'] for flank in flanks],[w,w]]
            if any(right[0] <= left[1] + EPS for left,right in zip(bounds,bounds[1:])):
                raise ValueError("公差区间允许切穿相邻边界，超出独立侧壁模型")
    events.sort(key=lambda e:e['threshold_depth'])
    return dict(pair=job['id'],gap_limit=limit,max_chisel=blade,depth=depth,
                flanks=flanks,thresholds_from_tip=events,slots=slots)


def summary(result):
    lines=[f"配合核量单  /  {result['pair']}  /  mm",
           f"固定 A 边，相对名义线的横向间隙。负值为干涉，允许上限 {result['gap_limit']:.3f}。",
           "侧壁     尾尖 [紧, 松]        尾根 [紧, 松]      从尾尖沿针板厚度量"]
    events=result['thresholds_from_tip']
    for flank in result['flanks']:
        marks=[]
        for item in events:
            if item['flank']==flank['name']:
                kind='干涉' if item['kind']=='interference' else '过松'
                marks.append(f"{kind}界 {item['threshold_depth']:.3f}")
        fields=[f"[{flank[end]['gap'][0]:+.3f}, {flank[end]['gap'][1]:+.3f}]" for end in ENDS]
        lines.append(f"{flank['name']:<7} {fields[0]:<19} {fields[1]:<19} {'，'.join(marks) or '容差内'}")
    if events:
        first=events[0]['threshold_depth']
        first_names=', '.join(e['flank']+(' 干涉' if e['kind']=='interference' else ' 过松')
                             for e in events if abs(e['threshold_depth']-first)<EPS)
        lines.append(f"最早达到超差边界：{first_names}，距尾尖 {first:.3f} mm。")
    else:
        lines.append("各侧壁在全深度均满足指定间隙。")
    worst=min(slot['worst_tool_margin'] for slot in result['slots'])
    lines.append(f"按最大刃宽 {result['max_chisel']:.3f} 检查。最小余宽 {worst:+.3f} mm。")
    show=[s for s in result['slots'] if s['worst_tool_margin']<-EPS or abs(s['worst_tool_margin']-worst)<EPS]
    for slot in show:
        board='尾板' if slot['board']=='tail' else '针板'
        end=min(ENDS,key=lambda e:slot[e][0])
        lines.append(f"  {board} · {slot['name']} · {('尾尖' if end=='tip' else '尾根')} 最窄 {slot[end][0]:.3f} mm")
    return '\n'.join(lines)
