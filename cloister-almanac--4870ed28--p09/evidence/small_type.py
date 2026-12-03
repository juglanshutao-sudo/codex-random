"""Measure closed counters in the same grayscale crops of February 4 and 5."""
from collections import deque
from pathlib import Path
import fitz


def counters(pixmap,threshold):
    w,h=pixmap.width,pixmap.height
    white={(x,y) for x in range(w) for y in range(h) if pixmap.pixel(x,y)[0]>threshold}
    holes=[]
    while white:
        seed=white.pop()
        queue=deque([seed])
        region=[seed]
        while queue:
            x,y=queue.popleft()
            for point in ((x,y-1),(x,y+1),(x-1,y),(x+1,y)):
                if point in white:
                    white.remove(point)
                    region.append(point)
                    queue.append(point)
        if all(0<x<w-1 and 0<y<h-1 for x,y in region):
            holes.append((min(x for x,y in region),len(region)))
    return sorted(holes)


if __name__=='__main__':
    for phase in ("before","after"):
        image=fitz.Pixmap(Path(__file__).with_name(f'reduction-{phase}.png'))
        for threshold in (135,160,180,200):
            enclosed=counters(image,threshold)
            print(phase, image.width,image.height,threshold,enclosed)
            assert len(enclosed)==1 and enclosed[0][0]>image.width/2
