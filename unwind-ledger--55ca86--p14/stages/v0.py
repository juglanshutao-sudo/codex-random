"""Normal-only baseline and dynamic oracle for the first acquisition."""
import json


def baseline(instructions):
    owned = False
    for op in instructions:
        if op == 'open':
            assert not owned
            owned = True
        elif op == 'close':
            assert owned
            owned = False
    return not owned


def trial(code, fail_at):
    live = set()
    reads = 0
    for op in code:
        if op == 'open':
            live.add(1)
        if op == 'read':
            reads += 1
            if reads == fail_at:
                return sorted(live)
        if op == 'close':
            live.remove(1)
    return sorted(live)


code = ['open', 'read', 'read', 'close']
print(json.dumps({'code': code, 'normal_only_accepts': baseline(code),
                  'remaining_by_fail_at': [trial(code, i) for i in (0, 1, 2)]}, indent=2))
