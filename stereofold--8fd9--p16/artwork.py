"""Original relief 'Pelagic bell', drawn directly as numerical depth."""
import math
from PIL import Image, ImageDraw, ImageFilter


def sample():
    w, h = 840, 396
    ground = Image.new('L', (w, h), 18)
    d = ImageDraw.Draw(ground)
    # Water layers: broad, low contrast ripples keep the bell in the foreground.
    for y in (65, 113, 180, 254, 339):
        pts = [(x, y + 6*math.sin(x/53+y)+4*math.sin(x/31)) for x in range(-5, w+6, 3)]
        d.line(pts, fill=34, width=3)
    # Eight independently tapering ribbons under a single bell.
    for i in range(8):
        tlen = 142 + int(40*math.sin(i*1.8))
        x0 = 326 + i*24
        for t in range(tlen):
            def point(u):
                return (x0 + u*(i-3.5)*0.12 + (11+u*0.05)*math.sin(u/21+i),
                        178 + u)
            d.line((point(t), point(t+1)), fill=125 + i*8, width=max(2, 10-t//24))
    for y in range(38, 206):
        for x in range(245, 598):
            nx, ny = (x-421)/150, (y-177)/120
            r2 = nx*nx + ny*ny
            edge = 181 + 7*math.cos((x-421)/11)
            if r2 <= 1 and y < edge:
                relief = 107 + 124*math.sqrt(max(0, 1-r2))
                groove = 17 * math.cos(nx*(8+5*(y-57)/124))
                ground.putpixel((x, y), int(relief+groove))
    for x, y, r in [(162,152,14),(187,117,8),(643,103,13),(669,67,7),(639,251,9)]:
        d.ellipse((x-r,y-r,x+r,y+r), fill=102)
        d.ellipse((x-r//2,y-r//2,x+r//2,y+r//2), fill=66)
    ground = ground.filter(ImageFilter.GaussianBlur(1.4))
    return f'P5\n{w} {h}\n255\n'.encode()+ground.tobytes()
