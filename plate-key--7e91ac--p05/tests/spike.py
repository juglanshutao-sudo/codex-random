"""Hand-labeled examples of half-frame and revision identity."""
import re
pattern = re.compile(r'(?P<roll>[^/]+)__(?P<frame>[0-9]+[Aa]?)(?:__v(?P<version>[0-9]+))?\.tif')
names = ['NW__008.tif','NW__8A.tif','NW__08a__v2.tif','NE__08a.tif','notes.tif']
keys = []
for name in names:
    match = pattern.fullmatch(name)
    if match:
        roll, edge, version = match.groups()
        key = (roll, int(edge.rstrip('Aa')), edge.upper().endswith('A'), int(version or 1))
        keys.append(key)
        print(name, '=>', key)
assert keys == [('NW',8,False,1),('NW',8,True,1),('NW',8,True,2),('NE',8,True,1)]
assert len(set(key[:3] for key in keys)) == 3
print('3 physical identifiers, 4 scans; mislabeled file withheld')
