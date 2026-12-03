"""Rotate the actual pixel mask and read fixed letter tiles underneath."""
from PIL import Image, ImageDraw
from itertools import chain

N = 6
TILE = 20
VALUES = ['潮退时你把船寄给我','信封里还夹着一粒盐','我把盐放回蓝色海图','明早的潮会替我回信']

def rotate_index(k):
    row, col = divmod(k,N)
    return col*N+N-1-row

def orbit(k):
    cells = [k]
    for _ in range(3):
        cells.append(rotate_index(cells[-1]))
    return cells

# Pick a repeatable authored hole per orbit, spread across the paper.
groups = sorted(set(tuple(sorted(orbit(k))) for k in range(N*N)))
mask = [group[choice] for group,choice in zip(groups,[0,2,1,3,1,0,3,2,0])]
ink = Image.new('1', (N*TILE, N*TILE))
pen = ImageDraw.Draw(ink)
for k in mask:
    r,c=divmod(k,N)
    pen.rectangle((c*TILE+3,r*TILE+3,c*TILE+16,r*TILE+16), fill=1)
print('Base cells:',sorted(mask))
for name,rotation in [('CW',Image.Transpose.ROTATE_270),('CCW',Image.Transpose.ROTATE_90)]:
    current=ink
    readings=[]
    for turn in range(4):
        cells=[k for k in range(N*N) if current.getpixel(((k%N)*TILE+10,(k//N)*TILE+10))]
        readings.append(cells)
        current=current.transpose(rotation)
    assert sorted(chain.from_iterable(readings))==list(range(36))
    fixed=['']*36
    for cells,words in zip(readings,VALUES):
        for k,word in zip(cells,words,strict=True):
            fixed[k]=word
    result=[''.join(fixed[k] for k in cells) for cells in readings]
    assert result==VALUES and current.tobytes()==ink.tobytes()
    print(name,readings,'=>', ' / '.join(result))
