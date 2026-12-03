"""Generate a numbered physical prototype, and a tactile reader from the outlines."""
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'src'))
from binding import face, point_string

def generate():
    elements = []
    for n in range(25):
        label = '-'.join(map(str,face(n)))
        elements.append(f'<g transform="translate({n%5*100+5} {n//5*65+5})" data-leaf="{n}" data-face="{label}"><polygon fill="none" stroke="black" points="{point_string(n)}"/><text x="10" y="31" font-size="10">{n:02} / {label}</text></g>')
    (HERE/'layout.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 325">' + ''.join(elements) + '</svg>')

def readback():
    pages = list(ET.parse(HERE/'layout.svg').getroot())
    counts = []
    for track, centre in zip(('water','queue','moon'),(11,30,49)):
        for y in range(centre-4,centre+5):
            for thumb_x in (89,90,91):
                read = []
                for i, page in enumerate(pages):
                    points = [tuple(map(int,p.split(','))) for p in page[0].get('points').split()]
                    cross = [x for (x,a),(xx,b) in zip(points,points[1:]+points[:1])
                             if min(a,b) <= y < max(a,b) and x == xx]
                    if min(cross) <= thumb_x < max(cross):
                        read.append(pages[i+1].get('data-face'))
                assert read == [f'{track}-{k}' for k in range(1,9)],read
        counts.append((track,read))
    return counts
if __name__ == '__main__':
    generate()
    for track,frames in readback():
        print(track, *frames)
    print('81 sampled cuts read eight ordered rectos each; 25 leaves including leader.')
