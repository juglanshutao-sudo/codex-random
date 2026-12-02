"""Two-up, short-edge duplex folios. Each face is viewed right way up."""


def _settings(pages, capacity, policy):
    if type(pages) is not int or pages < 1:
        raise ValueError('正文页数须为正整数')
    if type(capacity) is not int or capacity < 1:
        raise ValueError('每帖最多张数须为正整数')
    if policy not in ('pack', 'balance'):
        raise ValueError('尾帖策略须为 pack 或 balance')


def _sizes(total, capacity, policy):
    count = (total + capacity - 1) // capacity
    if policy == 'pack':
        return [capacity] * (count - 1) + [total - capacity * (count - 1)]
    small, larger_count = divmod(total, count)
    return [small + 1] * larger_count + [small] * (count - larger_count)


def impose(pages, capacity=4, policy='balance'):
    _settings(pages, capacity, policy)
    gatherings = []
    low = 1
    for size in _sizes((pages + 3) // 4, capacity, policy):
        high = low + size * 4 - 1
        gathering = []
        for offset in range(0, size * 2, 2):
            front = [high - offset, low + offset]
            back = [low + offset + 1, high - offset - 1]
            gathering.append({face: [p if p <= pages else None for p in pair]
                              for face, pair in [('front', front), ('back', back)]})
        gatherings.append(gathering)
        low = high + 1
    return {'schema': 'gather-proof/1', 'pages': pages, 'capacity': capacity,
            'policy': policy, 'gatherings': gatherings}


def audit(plan):
    """Read folded leaves from their physical positions, without imposing again."""
    if not isinstance(plan, dict) or plan.get('schema') != 'gather-proof/1':
        raise ValueError('清单格式无效')
    pages, capacity, policy = (plan.get(key) for key in ('pages', 'capacity', 'policy'))
    _settings(pages, capacity, policy)
    groups = plan.get('gatherings')
    if not isinstance(groups, list) or not all(isinstance(g, list) and g for g in groups):
        raise ValueError('书帖须为包含纸张的列表')
    sizes = list(map(len, groups))
    total = (pages + 3) // 4
    if sum(sizes) != total or sizes != _sizes(total, capacity, policy):
        raise ValueError('纸张总数或分帖厚度不符')
    reading = []
    for group in groups:
        inner_to_outer = []
        for sheet in group:
            if not isinstance(sheet, dict):
                raise ValueError('纸张缺少正反面')
            for face in ('front', 'back'):
                pair = sheet.get(face)
                if not isinstance(pair, list) or len(pair) != 2:
                    raise ValueError('每个纸面须有左右两个页位')
                if any(page is not None and type(page) is not int for page in pair):
                    raise ValueError('页位须为整数或 null')
            # Across the fold, the facing backside of front-right is back-left.
            reading.extend([sheet['front'][1], sheet['back'][0]])
            inner_to_outer.append([sheet['back'][1], sheet['front'][0]])
        for leaf in reversed(inner_to_outer):
            reading.extend(leaf)
    for position, actual in enumerate(reading, 1):
        expected = position if position <= pages else None
        if actual != expected:
            raise ValueError(f'成书第 {position} 页应为 {expected}，实际为 {actual}')
    return reading
