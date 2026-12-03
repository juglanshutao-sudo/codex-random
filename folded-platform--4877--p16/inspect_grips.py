"""Pixel checks of the rain scene. Distances include the drawn hand outline."""
from collections import deque
from math import sqrt
from PIL import Image


def ink(pixel):
    return all(abs(a-b)<26 for a,b in zip(pixel,(32,47,57)))


def grip_distance(picture, center, skin):
    # Restrict to the space between canopy and coat. Seed only shaft ink at y=98.
    local = picture.crop(((center-10)*4, 98*4, (center+9)*4, 108*4))
    pixels = local.load()
    width,height = local.size
    todo = deque((x,0) for x in range(width) if ink(pixels[x,0]))
    assert todo, "umbrella shaft missing"
    shaft = set(todo)
    while todo:
        x,y = todo.popleft()
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                v=(x+dx,y+dy)
                if (0<=v[0]<width and 0<=v[1]<height and v not in shaft and ink(pixels[v])):
                    shaft.add(v)
                    todo.append(v)
    hand=[(x,y) for y in range(4*4,height) for x in range(width)
          if all(abs(c-t)<12 for c,t in zip(pixels[x,y],skin))]
    assert hand, "hand fill missing"
    return sqrt(min((x-u)**2+(y-v)**2 for x,y in shaft for u,v in hand))/4


def shaft_count(picture, left, right):
    last=False
    count=0
    for x in range(left*4,right*4):
        dark=ink(picture.getpixel((x,95*4)))
        count += int(dark and not last)
        last=dark
    return count


def measure(picture, folded):
    return {"left_grip_mm":round(grip_distance(picture,90,(238,177,139)),3),
            "right_grip_mm":round(grip_distance(picture,207,(181,120,87)),3),
            "open_shaft_counts":[shaft_count(picture,80,95),shaft_count(picture,198,211)],
            "folded_shaft_count":shaft_count(folded,80,95)}


if __name__=="__main__":
    import sys,json
    from pathlib import Path
    path=Path(sys.argv[1]) if len(sys.argv)>1 else Path("evidence")
    print(json.dumps(measure(Image.open(path/"open-3.png"),Image.open(path/"folded-3.png")),indent=2))
