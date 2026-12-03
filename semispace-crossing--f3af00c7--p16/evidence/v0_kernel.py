"""The second reference to a self-cycle reuses its copy."""
old = {8: [('ref', 8), ('int', 8)]}
new = []
forward = {}

def move(value):
    tag, address = value
    if tag == 'int':
        return value
    if address not in forward:
        forward[address] = len(new)
        new.append(old[address][:])
    return ('ref', forward[address])

roots = list(map(move, [('ref', 8), ('ref', 8)]))
scan = 0
while scan < len(new):
    new[scan] = list(map(move, new[scan]))
    scan += 1
assert roots == [('ref', 0), ('ref', 0)]
assert new == [[('ref', 0), ('int', 8)]]
print(f'roots={roots}  copied={len(new)}  fields={new[0]}')
