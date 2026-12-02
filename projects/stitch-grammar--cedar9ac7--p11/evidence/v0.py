"""Probe: two rows from a named, asymmetric cast-on; IDs in chart order."""
cast = list("ABCD")
first_work = list(reversed(cast))
# K, K2TOG, KFB. Work order D, (C,B), A twice.
rs = list(reversed([(first_work[0],), tuple(first_work[1:3]), (first_work[3],), (first_work[3],)]))
assert rs == [('A',), ('A',), ('C', 'B'), ('D',)]
# WS: K2TOG, K, YO, K. CO ancestry deduplicates after the split converges.
ws = [tuple(dict.fromkeys(rs[0] + rs[1])), rs[2], (), rs[3]]
assert ws == [('A',), ('C', 'B'), (), ('D',)]
print("CO chart:", cast)
print("RS chart:", rs)
print("WS chart:", ws)
