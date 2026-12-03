"""Read the player PDF page 5 render at grid-cell centers without opening the key or the stamps."""
from pathlib import Path
from PIL import Image
im=Image.open(Path(__file__).with_name('reader-page-5.png')).convert('L')
plates = {}
for key,x,y in [('A2-A1',66,286),('C2-D2',434,286),('E4-E3',66,565),('E6-E5',434,565),('A6-B6',66,845)]:
    plates[key]={chr(65+i)+str(j+1) for i in range(9) for j in range(9) if im.getpixel((int(x+16.13*(i+.5)),int(y+16.13*(j+.5))))<140}
union = set.union(*plates.values())
for name,ink in plates.items():
    print(name, len(ink), 'inked squares. Missing from union:',sorted(union-ink))
