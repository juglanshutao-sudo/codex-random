"""Replay independently specified rule premises, or evaluate a countermodel directly."""
from syntax import atoms, parse, show

# Signed sequent arithmetic. A pair specifies the side and the operand number
# (1 is the first operand). Each inner tuple is one premise after focus removal.
SCHEMES = {
    'notL': ('!', ((('R', 1),),)),
    'notR': ('!', ((('L', 1),),)),
    'andL': ('&', ((('L', 1), ('L', 2)),)),
    'andR': ('&', ((('R', 1),), (('R', 2),))),
    'orL':  ('|', ((('L', 1),), (('L', 2),))),
    'orR':  ('|', ((('R', 1), ('R', 2)),)),
    'impL': ('->', ((('R', 1),), (('L', 2),))),
    'impR': ('->', ((('L', 1), ('R', 2)),)),
}


def evaluate(node, assignment):
    if len(node) == 1:
        return assignment[node[0]]
    a = evaluate(node[1], assignment)
    if node[0] == '!':
        return not a
    b = evaluate(node[2], assignment)
    return {'&': a and b, '|': a or b, '->': not a or b}[node[0]]


def sequent_text(context):
    def side(label):
        return ', '.join(sorted(show(node) for sign, node in context if sign == label))
    return f"{side('L')} ⊢ {side('R')}".strip()


def verify(cert, expected=None, observe=None):
    if not isinstance(cert, dict) or cert.get('format') != 'proof-loom/1':
        raise ValueError('unsupported certificate format')
    formula = parse(cert.get('formula'))
    if expected is not None and formula != parse(expected):
        raise ValueError('certificate formula differs from requested formula')
    header = {'format', 'kind', 'formula'}
    if cert.get('kind') == 'countermodel' and set(cert) == header | {'assignment'}:
        model = cert['assignment']
        if not isinstance(model, dict) or set(model) != atoms(formula):
            raise ValueError('assignment must cover exactly the original variables')
        if any(type(value) is not bool for value in model.values()):
            raise ValueError('assignment values must be JSON booleans')
        if evaluate(formula, model):
            raise ValueError('assignment makes the goal true')
        return f"Verified countermodel · formula is false · {len(model)} variables"
    if cert.get('kind') != 'proof' or set(cert) != header | {'root'}:
        raise ValueError('invalid certificate fields or kind')
    count = 0

    def replay(node, context, path):
        nonlocal count
        count += 1
        if count > 20000:
            raise ValueError('proof exceeds 20000 nodes')
        if not isinstance(node, dict) or set(node) != {'rule', 'focus', 'children'}:
            raise ValueError(f'{path}: invalid node fields')
        rule, name, children = node['rule'], node['focus'], node['children']
        if not isinstance(rule, str) or not isinstance(name, str) or not isinstance(children, list):
            raise ValueError(f'{path}: invalid rule, focus or children type')
        if rule == 'id':
            candidates = [f for s, f in context if s == 'L' and ('R', f) in context]
            if children or not any(show(f) == name for f in candidates):
                raise ValueError(f'{path}: identity needs the same focus on both sides and no premises')
        else:
            if rule not in SCHEMES:
                raise ValueError(f'{path}: unknown rule {rule!r}')
            op, premises = SCHEMES[rule]
            side = rule[-1]
            focus = next((f for s, f in context if s == side and f[0] == op and show(f) == name), None)
            if focus is None:
                raise ValueError(f'{path}: no matching principal formula on {side}')
            if len(children) != len(premises):
                raise ValueError(f'{path}: {rule} requires {len(premises)} premises')
        if observe:
            observe(path, context, rule, name)
        if rule != 'id':
            rest = context - {(side, focus)}
            for i, (child, additions) in enumerate(zip(children, premises), 1):
                expanded = rest.union((sign, focus[j]) for sign, j in additions)
                replay(child, expanded, f'{path}.{i}')

    replay(cert['root'], {('R', formula)}, '1')
    return f"Verified proof · {count} nodes"
