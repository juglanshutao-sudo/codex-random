"""Written-order page plans with disjoint action windows."""
from fractions import Fraction as F


def budget(edge, share_left, share_right):
    before = edge['before']
    after = edge['after']
    if share_left and edge['left_all_rest']:
        before /= 2
    if share_right and edge['right_all_rest']:
        after /= 2
    return before, after


def allocate(edge, share_left, share_right, required):
    before, after = budget(edge, share_left, share_right)
    seconds = before + after
    status = 'review' if edge['caveats'] else ('fits' if seconds >= required else 'short')
    if edge['held']:
        reason = '跨小节延音：' + '、'.join(edge['held'])
    elif not edge['before'] and not edge['after']:
        reason = '线前需奏至小节末，线后立即接音'
    elif seconds < required:
        reason = f'翻页时段还差 {float(required-seconds):.3f} 秒'
    else:
        reason = '可在所列区间完成翻页'
    if before < edge['before'] or after < edge['after']:
        reason += '。相邻两次翻页平分共用休止小节'
    if edge['caveats']:
        reason += '。' + '；'.join(edge['caveats'])
    return dict(edge, start=edge['at']-before, end=edge['at']+after, seconds=seconds,
                status=status, reason=reason)


def boundaries(bars, clock, required):
    edges = []
    for i, (a, b) in enumerate(zip(bars, bars[1:]), 1):
        cut = a.end
        last = max((n.end for n in a.notes), default=a.start)
        first = min((n.start for n in b.notes), default=b.end)
        ending = [n for n in a.notes if n.end == last]
        starting = [n for n in b.notes if n.start == first]
        held = sorted({n.label for n in ending if n.end == cut and 'start' in n.ties}
                      & {n.label for n in starting if n.start == cut and 'stop' in n.ties})
        at = clock.seconds(cut)
        edge = dict(after_index=i, before_label=a.label, next_label=b.label, at=at,
                    before=at-clock.seconds(last), after=clock.seconds(first)-at,
                    caveats=sorted(set(a.caveats+b.caveats)), held=held,
                    left_all_rest=not a.notes, right_all_rest=not b.notes,
                    release=sorted({n.label for n in ending}),
                    attack=sorted({n.label for n in starting}))
        edges.append(allocate(edge,False,False,required))
    return edges


def physical(page_number, layout):
    return layout == 'single' or page_number % 2 == 1


def scheduled_edges(sizes, edges, required, layout):
    selected = set()
    last = 0
    for p, size in enumerate(sizes[:-1], 1):
        last += size
        if physical(p, layout):
            selected.add(last)
    result = []
    for i, edge in enumerate(edges, 1):
        if 'before' in edge:
            edge = allocate(edge, i in selected and i-1 in selected,
                            i in selected and i+1 in selected, required)
        result.append(dict(edge, physical_turn=i in selected))
    return result


def metrics(sizes, edges, required, cap, layout):
    planned = scheduled_edges(sizes,edges,required,layout)
    turns = [e for e in planned if e['physical_turn']]
    return (sum(e['status'] != 'fits' for e in turns),
            sum(max(F(0), required - e['seconds']) for e in turns),
            len(sizes), sum((cap-s)**2 for s in sizes))


def paginate(n, edges, required, cap, layout):
    # Charge the turn at the START of a newly laid-out page. Only now do we
    # know both whether its preceding turn is adjacent (stored in the state)
    # and whether its following physical turn will be adjacent.
    cost_by_gap = []
    for e in edges:
        options = {}
        for left in (False,True):
            for right in (False,True):
                window = allocate(e,left,right,required) if 'before' in e else e
                options[left,right] = (window['status'] != 'fits',
                                       max(F(0),required-window['seconds']))
        cost_by_gap.append(options)
    costs = {(0,0,False):(0,F(0),0,0)}
    back = {}
    for start in range(n):
        for parity in (0,1):
            for shared_previous in (False,True):
                prev = (start,parity,shared_previous)
                if prev not in costs:
                    continue
                bad, short, count, space = costs[prev]
                start_turn = start>0 and physical(count,layout)
                for end in range(start+1,min(n,start+cap)+1):
                    end_turn = end<n and physical(count+1,layout)
                    shared_next = start_turn and end_turn and end==start+1
                    extra, loss = cost_by_gap[start-1][shared_previous,shared_next] if start_turn else (0,0)
                    cost = (bad+extra,short+loss,count+1,space+(cap-(end-start))**2)
                    key = (end,1-parity,shared_next)
                    if key not in costs or cost < costs[key]:
                        costs[key] = cost
                        back[key] = prev
    curr = min((k for k in costs if k[0]==n),key=costs.get)
    sizes = []
    while curr[0]:
        prev = back[curr]
        sizes.append(curr[0]-prev[0])
        curr = prev
    return list(reversed(sizes))
