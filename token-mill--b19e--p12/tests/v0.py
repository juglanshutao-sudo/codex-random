from mill import Machine, MillError, Rule

m = Machine([Rule('IF', 'if'), Rule('ID', '[a-z]+'), Rule('WS', ' +', True)])
assert [t['rule'] for t in m.scan('if ifx')] == ['IF', 'ID']
assert m.inspect()['conflicts'][0]['input'] == 'if'
try:
    Machine([Rule('BAD', '(a?|b*)')])
except MillError as e:
    assert e.detail['code'] == 'nullable'
else:
    raise AssertionError('nullable rule accepted')
print('V0 literal/class/quantifier compilation, maximal munch, equal-length witness and nullable rejection passed')
print(m.inspect())
