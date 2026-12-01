"""Original paper-cut miniature, Tide Signal. All coordinates are in shot space."""
import csv
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
W, H, S = 432, 244, 3
rng = random.Random(221)


class Paper:
    def __init__(self):
        self.im = Image.new('RGBA', (W*S, H*S))
        self.pen = ImageDraw.Draw(self.im)

    def coords(self, points):
        return [(round(x*S), round(y*S)) for x, y in points]

    def poly(self, points, color):
        self.pen.polygon(self.coords(points), fill=color)

    def line(self, points, color, w=1):
        self.pen.line(self.coords(points), fill=color, width=round(w*S), joint='curve')

    def oval(self, x, y, rx, ry, color):
        self.pen.ellipse(self.coords([(x-rx, y-ry), (x+rx, y+ry)]), fill=color)

    def save(self, name):
        self.im.resize((W,H), Image.Resampling.LANCZOS).save(ROOT/'cels'/f'{name}.png', optimize=True)


def harbor():
    p = Paper()
    for y in range(H):
        t = min(y/157, 1)
        col = tuple(round(a+(b-a)*t) for a,b in zip((27,41,66), (236,149,115)))
        p.poly([(0,y),(W,y),(W,y+1),(0,y+1)],col)
    p.oval(318,70,25,25,'#ffd6a4')
    for _ in range(65):
        x,y = rng.randrange(W),rng.randrange(3,88)
        if (x-318)**2+(y-70)**2>770:
            p.oval(x,y,.5,.5,'#f8dccc')
    for x,y,half in [(15,69,23),(246,94,22),(355,81,16),(290,102,36),(409,105,23)]:
        p.poly([(x-half,y+2),(x-1,y-1),(x+half,y),(x+half+8,y+2)], '#c88e8a')
    p.poly([(0,129),(47,115),(73,124),(121,111),(159,127),(198,121),(245,127),(292,111),(314,117),(349,95),(366,99),(384,93),(432,107),(432,164),(0,164)],'#836f80')
    p.poly([(0,143),(70,130),(90,133),(129,123),(150,131),(187,129),(208,137),(245,134),(300,138),(335,116),(349,122),(371,111),(397,121),(432,113),(432,164),(0,164)],'#536477')
    p.poly([(0,147),(W,147),(W,H),(0,H)], '#344f63')
    for _ in range(250):
        y = rng.randrange(148,H)
        x = rng.randrange(-12,W)
        color = rng.choice(['#57717a','#456574','#738084','#2b495e'])
        if abs(x-318) < (y-135)*.38 and rng.random() < .85:
            color = rng.choice(['#e9b587','#c19883'])
        p.line([(x,y),(x+rng.randrange(3,17),y)],color,.6)
    p.poly([(0,128),(17,129),(39,122),(57,127),(75,119),(94,123),(111,122),(127,133),(142,136),(154,145),(175,148),(152,152),(100,151),(87,155),(52,153),(29,158),(0,158)],'#273f50')
    p.poly([(0,146),(38,143),(66,147),(97,142),(135,144),(150,148),(87,149),(28,155),(0,153)],'#455868')
    # Weatherboard keeper's cottage and octagonal lantern house
    p.poly([(39,122),(39,109),(68,109),(68,125)],'#e8be9e')
    p.poly([(33,111),(43,101),(62,102),(72,111)],'#8d5459')
    for x in (43,51,61):
        p.poly([(x,113),(x+3,113),(x+3,118),(x,118)],'#4c5863')
    p.poly([(72,122),(79,69),(88,69),(96,124)],'#e4bfaa')
    p.poly([(84,70),(88,70),(96,124),(87,123)],'#af8c88')
    p.poly([(76,93),(91,94),(92,102),(75,101)],'#af5657')
    p.poly([(79,74),(90,74),(90,79),(78,78)],'#aa5758')
    p.poly([(75,68),(91,68),(90,72),(77,72)],'#2b4453')
    p.poly([(77,58),(89,58),(89,67),(77,67)],'#f6d6a7')
    for x in (77,81,86,89):
        p.line([(x,58),(x,67)],'#334656',.8)
    p.poly([(74,59),(83,51),(92,59)],'#303e50')
    p.line([(83,51),(83,47)],'#283f53',1)
    for x,y in [(7,129),(19,128),(122,135),(111,128),(27,126)]:
        p.line([(x,y),(x,y-8)],'#263d49')
        p.poly([(x,y-10),(x-4,y-2),(x+4,y-2)],'#263d49')
    p.save('harbor')


def signal(k):
    p=Paper()
    end, spread, opacity = [(198,4,20),(301,13,29),(425,22,38),(309,14,27),(206,5,19)][k]
    p.poly([(89,62),(end,62-spread),(end,63+spread),(89,65)], (255,232,161,opacity))
    p.oval(84,63,3,2,'#ffe4a9')
    p.save(f'lamp{k+1}')


def vessel(k):
    p=Paper()
    phase=k*math.tau/8
    dx,dy=4*math.sin(phase),1.9*math.cos(phase)
    lean=1.9*math.sin(phase-.55)
    def points(coords):
        return [(x+dx+(173-y)*lean*.013, y+dy) for x,y in coords]
    def poly(coords,c):
        p.poly(points(coords),c)
    def line(coords,c,w=1):
        p.line(points(coords),c,w)
    # The orange lug sail folds in three broad strips.
    poly([(219,107),(223,160),(191,158)], '#f5c99a')
    poly([(221,101),(246,114),(257,146),(225,154)], '#e99371')
    poly([(222,103),(247,116),(250,123),(223,115)], '#f4b58b')
    poly([(223,123),(252,131),(254,137),(224,135)], '#bd6e63')
    poly([(224,143),(256,140),(257,146),(225,154)], '#f4b68c')
    for a,b in [((187,169),(219,104)),((264,167),(246,114)),((223,158),(257,147))]:
        line([a,b], '#e5bf9f',.7)
    line([(222,169),(219,98)], '#313d4b',1.5)
    line([(216,99),(246,112)], '#513f45',1.4)
    poly([(219,99),(217,93),(204,95),(211,99)],'#c66660')
    poly([(182,164),(209,168),(245,168),(268,161),(257,174),(240,177),(200,176)], '#203949')
    line([(183,165),(211,170),(241,170),(267,162)],'#f2bc8d',1.7)
    poly([(235,166),(237,158),(241,157),(245,165)], '#384959')
    p.oval(*points([(239,155)])[0],2.2,2.4,'#d5a685')
    # Reflection is broken apart by ripples; never baked into the sea.
    for x,y,length in [(192,181,24),(216,181,42),(206,185,23),(233,187,13),(220,193,12)]:
        line([(x,y),(x+length,y)],(228,167,137,112),1)
    p.save(f'boat{k+1}')


def wake(k):
    p=Paper()
    for x,y,w in [(174,171,11),(186,176,14),(252,178,16),(266,170,9)]:
        p.line([(x-k,y+k%2),(x+w+k*1.7,y+k%2)],(249,219,170,145-k*25),.8)
    p.save(f'wake{k+1}')


if __name__ == '__main__':
    harbor()
    for i in range(5): signal(i)
    for i in range(8): vessel(i)
    for i in range(3): wake(i)
    (ROOT/'shot.json').write_text(json.dumps(dict(version=1,title='潮间信号 / Tide Signal',size=[W,H],fps=12,layers=['port','light','boat','foam']),indent=2,ensure_ascii=False)+'\n')
    prev=[None]*4
    with (ROOT/'sheet.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f)
        writer.writerow(['frame','port','light','boat','foam','note'])
        for i in range(32):
            light = [0,0,1,2,3,3,3,4,5,0,0,0,0,0,0,0][i//2]
            foam = [0,0,0,1,2,3,0,0][(i//2)%8]
            state=['harbor', f'lamp{light}' if light else '-', f'boat{i//4+1}',f'wake{foam}' if foam else '-']
            note={0:'入夜 / settle',4:'灯起',8:'照向远岸',18:'熄灯',24:'回摆',31:'接首格'}.get(i,'')
            writer.writerow([i+1,*[v if v!=old else '.' for v,old in zip(state,prev)],note])
            prev=state
