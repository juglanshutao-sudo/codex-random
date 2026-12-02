"""Standalone tuple-expression spike. Seeded oracles are independent of evaluator."""
from itertools import product

def parse(rules, text):
    def run(expr, pos):
        op, *xs = expr
        if op == 'lit':
            return (pos + len(xs[0]), ()) if text.startswith(xs[0], pos) else None
        if op == 'ref':
            result = run(rules[xs[0]], pos)
            if result is not None:
                end, children = result
                return end, ((xs[0], pos, end, children),)
        if op == 'or':
            for x in xs:
                result = run(x, pos)
                if result is not None:
                    return result
        if op == 'seq':
            children = ()
            for x in xs:
                result = run(x, pos)
                if result is None:
                    return None
                pos, extra = result
                children += extra
            return pos, children
        if op in ('?', '+'):
            first = run(xs[0], pos)
            if first is None:
                return (pos, ()) if op == '?' else None
            if op == '?':
                return first
            children = ()
            while first is not None:
                end, extra = first
                if end == pos:
                    raise ValueError('zero progress')
                pos, children = end, children + extra
                first = run(xs[0], pos)
            return pos, children
        return None
    result = run(('ref', 'Input'), 0)
    return result[1] if result and result[0] == len(text) else None

def trial(alphabet, max_count=100000):
    a, b = alphabet
    lit = lambda s: ('lit', s)
    ref = lambda s: ('ref', s)
    old = {'Input': ('or', ref('Group'), lit(b+a), lit(a)), 'Group': lit(a+b)}
    new = {'Input': ('or', ref('Pair'), lit(b+b), lit(a)), 'Pair': lit(a+b)}
    expected = {'added': b+b, 'removed': b+a, 'tree': a+b}
    found, counts, complete = {}, 0, -1
    for n in range(7):
        for pieces in product(alphabet, repeat=n):
            if counts == max_count:
                return found, counts, complete
            s = ''.join(pieces)
            left, right = parse(old,s), parse(new,s)
            kind = 'added' if left is None and right else 'removed' if left and right is None else 'tree' if left != right else None
            if kind:
                assert s == expected[kind]
                found.setdefault(kind,s)
            counts += 1
        complete = n
    assert found == expected
    return found, counts, complete

for chars in ('ab', '01'):
    print(chars, trial(chars))
print('budget 5', trial('ab',5))
assert parse({'Input':('seq',('or',('lit','a'),('lit','ab')),('lit','c'))},'abc') is None
assert parse({'Input':('seq',('+',('lit','a')),('?',('lit','b')))},'aaab')
try:
    parse({'Input':('+',('lit',''))},'')
except ValueError as error:
    print('guard',error)
else:
    raise AssertionError('loop guard required')
