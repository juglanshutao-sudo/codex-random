"""Read only player-sheet page rasters, sample interior ink and register physical layers."""
from PIL import Image, ImageStat
from itertools import product
from pathlib import Path
current = Path(__file__).parent
def grid(page, x, y, span):
    im=Image.open(current/f'final-field-{page}.png').convert('L')
    cell=span/9
    return {(i,j) for j in range(9) for i in range(9)
        if ImageStat.Stat(im.crop((x+cell*(i+.15),y+cell*(j+.15),x+cell*(i+.85),y+cell*(j+.85)))).median[0]<160}
names=['A2→A1','C2→D2','E4→E3','E6→E5','A6→B6']
brasses=[grid(5,x,y,171) for x,y in [(127,286),(496,286),(127,565),(496,565),(127,845)]]
raw=[grid(6,x,y,177) for x,y in [(117,335),(485,335),(117,703),(485,703)]]
def turn(s,n):
    if n==0:return s
    return turn({(8-y,x) for x,y in s},n-1)
def show(cells):
    return '\n'.join(''.join('#' if (i,j) in cells else '.' for i in range(9)) for j in range(9))
sets=[turn(s,t) for s,t in zip(raw,[3,1,2,0])]
seal=set.union(*sets)
print('Correctly registered sealed picture from physical stamps (3,1,2,0 quarter-turns):\n'+show(seal))
print('Populations, union, common core:',[len(b) for b in brasses],len(set.union(*brasses)),len(set.intersection(*brasses)))
print('Symmetric difference, pairwise:',[[len(b^c) for c in brasses] for b in brasses])
for i in range(4):
    incomplete=set.union(*(s for j,s in enumerate(sets) if i!=j))
    names_with_ink=[names[j] for j,b in enumerate(brasses) if incomplete<=b]
    print('Without stamp',i+1, 'possible approaches:',names_with_ink)
    assert len(names_with_ink)>=2
matches=[]
for turns in product(range(4),repeat=4):
    result=set.union(*(turn(s,t) for s,t in zip(raw,turns)))
    for j,b in enumerate(brasses):
        if result==b: matches.append((turns,names[j]))
print('All 256 orientation sets, every plate; exact matches:',matches)
assert matches==[((3,1,2,0),'C2→D2')],matches
assert all(len(b)==len(brasses[0]) for b in brasses)
assert set.union(*brasses) not in brasses
