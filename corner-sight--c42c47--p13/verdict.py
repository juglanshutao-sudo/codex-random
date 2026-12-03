"""Human-readable explanation shared by an SVG, its description and stdout."""


def describe(result, policy):
    out = result['outcomes'][policy]
    actual = '目标可见' if out['visible'] else '目标受阻'
    expected = '可见' if out['expected'] else '受阻'
    status = '通过' if out['passed'] else '失败'
    if out['first']:
        event = next(e for e in result['events'] if e['t'] == out['first']['t'])
        cells = out['first']['cells']
        parts = []
        if event['entered'] in cells:
            parts.append('进入墙格')
        if any(p in event['grazed'] for p in cells):
            parts.append('擦到墙角')
        why = '同刻'.join(parts)
    elif result['outcomes']['closed']['first']:
        why = '仅擦墙角，开方格允许通行'
    else:
        why = '路径未触墙'
    return actual, expected, status, why
