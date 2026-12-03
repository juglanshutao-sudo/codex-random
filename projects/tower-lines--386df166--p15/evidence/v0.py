"""Independent feasibility sketch. Literal pair mappings for six bells."""
transpositions = {'x': (1,0,3,2,5,4), '16': (0,2,1,4,3,5), '12': (0,1,3,2,5,4)}
half = ['x','16'] * 3
lead = half + list(reversed(half[:-1])) + ['12']
rows = ['123456']
for change in lead * 5:
    rows.append(''.join(rows[-1][i] for i in transpositions[change]))
print('expanded lead:', ' '.join(lead))
print('heads:', *rows[::12])
print('changes:', len(rows)-1, 'distinct before closure:', len(set(rows[:-1])))
assert len(set(rows[:-1])) == 60 and rows[12] == '135264' and rows[60] == rows[0]
