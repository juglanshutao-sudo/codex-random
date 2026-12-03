"""Compare explicit alternative event markings against the recorded event times."""
import json
import math
from dataclasses import replace
from profile_io import EVENTS, PHASES
from phase_math import compare


def unique_keys(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f'候选文件有重复字段 {key!r}')
        data[key] = value
    return data


def read_candidates(path, profiles):
    items = json.loads(path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
    if not isinstance(items, list) or not items:
        raise ValueError('候选文件需含至少一个具名候选')
    observed = '原始标记'
    names = {observed}
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict) or set(item) - {'name','reason','A','B'}:
            raise ValueError(f'候选 {index} 仅接受 name、reason、A、B')
        name = item.get('name')
        reason = item.get('reason')
        if not isinstance(name, str) or not name.strip() or '\n' in name or '\r' in name or name.strip() in names:
            raise ValueError(f'候选 {index} 需要唯一、非空的单行名称，原始标记为保留名')
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f'候选 {name!r} 缺少 reason，请写明假设依据')
        name = name.strip()
        names.add(name)
        shifted = []
        changed = False
        for label, profile in zip('AB',profiles):
            offsets = item.get(label,{})
            if not isinstance(offsets, dict) or set(offsets) - set(EVENTS):
                raise ValueError(f'候选 {name!r} 的 {label} 仅接受 {", ".join(EVENTS)}')
            anchors = profile.anchors.copy()
            for event, offset in offsets.items():
                if type(offset) not in (int,float) or not math.isfinite(offset):
                    raise ValueError(f'候选 {name!r} 的 {label}.{event} 要求有限秒数')
                i = EVENTS.index(event)
                anchors[i] += offset
                if not math.isfinite(anchors[i]):
                    raise ValueError(f'候选 {name!r} 的 {label}.{event} 时刻溢出')
            if any(y <= x for x,y in zip(anchors,anchors[1:])):
                raise ValueError(f'候选 {name!r} 的 {label} 破坏事件顺序 CHARGE < DRYe < FCs < DROP')
            changed |= anchors != profile.anchors
            shifted.append(replace(profile,anchors=anchors))
        if not changed:
            raise ValueError(f'候选 {name!r} 须至少变更一个事件的时刻')
        yield name,reason.strip(),shifted


def verdict(values, epsilon):
    valid = [v for v in values if v is not None]
    if not valid:
        return None,None,'均无覆盖'
    signs = {(-1 if v < -epsilon else 1 if v > epsilon else 0) for v in valid}
    if -1 in signs and 1 in signs:
        outcome = '出现正负反转'
    elif len(signs)>1:
        outcome = '与零差切换'
    elif all(v is not None for v in values):
        outcome = '方向一致'
    else:
        outcome = '仅有覆盖者同向'
    return min(valid),max(valid),outcome


def analyze(path,profiles,limit,baseline,baseline_gaps):
    all_stats, all_anchors, all_gaps = [], [], []
    def record(name,reason,shifted,stats,gaps,kind):
        tags = dict(kind=kind,case=name)
        for row in stats:
            all_stats.append({**tags,**row})
        for row in gaps:
            all_gaps.append({**tags,**row})
        for label,profile,new in zip('AB',profiles,shifted):
            for ev,old,t in zip(EVENTS,profile.anchors,new.anchors):
                all_anchors.append({**tags,'batch':label,'event':ev,'recorded_s':old,'applied_s':t,
                                    'offset_s':t-old,'profile_file':profile.source['file'],
                                    'recorded_source':' / '.join(profile.source['events'][ev]['sources']),
                                    'reason':reason})
    record('原始标记','导出或事件侧表中的实录时刻',profiles,baseline,baseline_gaps,'实录对照')
    for name,reason,shifted in read_candidates(path,profiles):
        stats,_,gaps = compare(*shifted,limit)
        record(name,reason,shifted,stats,gaps,'假设重算')
    ranges = []
    for phase in PHASES:
        rows = [row for row in all_stats if row['phase']==phase]
        duration = [row['delta_s'] for row in rows]
        temp = [row['mean_B_minus_A_C'] for row in rows]
        dmin,dmax,dresult = verdict(duration,1e-9)
        tmin,tmax,tresult = verdict(temp,1e-6)
        def witness(values, target):
            if target is None:
                return ''
            return next(row['case'] for row,value in zip(rows,values) if value==target)
        ranges.append(dict(phase=phase,recorded_delta_s=duration[0],min_delta_s=dmin,max_delta_s=dmax,
                           min_delta_case=witness(duration,dmin),max_delta_case=witness(duration,dmax),
                           duration_direction=dresult,recorded_signed_C=temp[0],min_signed_C=tmin,max_signed_C=tmax,
                           min_temp_case=witness(temp,tmin),max_temp_case=witness(temp,tmax),
                           temp_direction=tresult,min_coverage=min(row['common_fraction'] for row in rows),
                           max_coverage=max(row['common_fraction'] for row in rows),
                           no_temp_count=temp.count(None),total_markings=len(rows)))
    return ranges,all_stats,all_anchors,all_gaps


def readout(ranges):
    lines = ['事件标记敏感性分析',
             '原始标记采用已记录事件。假设重算只移动事件时刻，两批的采样、单位与缺口判据均沿用原档。',
             '下列范围取遍原始标记与文件中列出的离散候选。温差为共同覆盖内的有符号均差 B−A。','']
    def show(value):
        return '无共同观测' if value is None else f'{value:+.4f}'
    for row in ranges:
        if row['min_signed_C'] is None:
            temperature = '所有标记均无共同观测，温差无法判断。'
        else:
            temperature = (f"实录 {show(row['recorded_signed_C'])}；"
                           f"最低 {show(row['min_signed_C'])}（{row['min_temp_case']}），"
                           f"最高 {show(row['max_signed_C'])}（{row['max_temp_case']}），{row['temp_direction']}。")
        lines.extend([row['phase'],
            f"  B−A 时长：实录 {row['recorded_delta_s']:+g} 秒；最低 {row['min_delta_s']:+g} 秒（{row['min_delta_case']}），最高 {row['max_delta_s']:+g} 秒（{row['max_delta_case']}），{row['duration_direction']}。",
            f'  温差 °C：{temperature}',
            f"  共同覆盖 {row['min_coverage']:.2%} 至 {row['max_coverage']:.2%}；{row['no_temp_count']}/{row['total_markings']} 组标记无共同观测。",''])
    lines.extend(['cases.csv 可定位改变方向的候选，anchors.csv 含每个情景沿用或移动的原始标记及出处。',
                  'gaps.csv 列出各候选重新计算的空窗及双批次原时钟。'])
    return '\n'.join(lines)+'\n'
