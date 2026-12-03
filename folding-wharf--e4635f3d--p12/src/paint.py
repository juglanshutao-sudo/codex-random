"""The edition uses millimetres, measured from each front's upper left."""
import math
import random

import fitz

MM = 72 / 25.4
W, H = 240, 144
INK = "#192c39"
DEEP = "#233d49"
TEAL = "#365d66"
SEA = "#628582"
MIST = "#9aafa0"
CREAM = "#f6e4b7"
YELLOW = "#f4be67"
CLAY = "#c86b51"
RED = "#b44740"
BLUE = "#577e88"
PAPER = "#fff8e7"
WATER = "#76a9b0"
GLINT = "#cee4d5"


def rgb(value):
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))


class Board:
    def __init__(self, page, x=0, y=0, scale=1):
        self.page, self.x, self.y, self.s = page, x, y, scale

    def child(self, x, y, scale=1):
        return Board(self.page, self.x + x*self.s, self.y+y*self.s, self.s*scale)

    def xy(self, x, y):
        return fitz.Point((self.x + self.s*x)*MM, (self.y + self.s*y)*MM)

    def poly(self, points, fill=None, line=None, width=.5, closed=True):
        path = self.page.new_shape()
        path.draw_polyline([self.xy(*v) for v in points])
        path.finish(color=rgb(line) if line else None, fill=rgb(fill) if fill else None,
                    width=width*self.s*MM, closePath=closed, lineJoin=1, lineCap=1)
        path.commit()

    def line(self, pts, color, width=.55):
        self.poly(pts, None, color, width, False)

    def rect(self, x, y, w, h, fill):
        self.poly([(x,y), (x+w,y), (x+w,y+h), (x,y+h)],fill)

    def oval(self, x,y,w,h,fill,line=None,width=.5):
        path=self.page.new_shape()
        path.draw_oval(fitz.Rect(self.xy(x,y),self.xy(x+w,y+h)))
        path.finish(fill=rgb(fill),color=rgb(line) if line else None,width=width*self.s*MM)
        path.commit()


def backdrop(b, stage):
    b.rect(0,0,W,H, [DEEP,TEAL,DEEP,TEAL,DEEP,TEAL][stage-1])
    # Overlapping wharf-side roofs, lit panes and lapped roof boards.
    for j,(x,top,w) in enumerate([(3,53,37),(43,45,32),(80,51,44),(132,42,29),(170,51,30),(207,46,32)]):
        b.poly([(x,top+4),(x+w*.45,top-5),(x+w,top+1),(x+w,81),(x,81)],INK)
        for k in range(3):
            b.rect(x+4+7*k,top+10,3,4,SEA if (j+k+stage)%4 else YELLOW)
    b.poly([(0,87),(240,72),(240,101),(0,117)],SEA)
    b.poly([(0,94),(240,81),(240,84),(0,98)],INK)
    b.poly([(0,101),(240,86),(240,89),(0,104)],MIST)
    b.poly([(0,115),(240,92),(240,144),(0,144)],DEEP)
    for x in range(-10,241,34):
        a=max(0,x)
        b.line([(a,127),(min(239,a+19),143)],TEAL,.5)
    rng=random.Random(200+stage)
    # Engraved rain strokes, staggered and kept inside the trim.
    for _ in range(90):
        x=rng.uniform(2,235);y=rng.uniform(5,135)
        b.line([(x,y),(x-1.7,y+2.6)],SEA,.21)
    # Bottom board and roof fascia hold the six scenes in one place.
    b.poly([(0,0),(240,0),(240,7),(0,15)],INK)
    b.line([(1,16),(239,8)],SEA,.6)


def bench(b,x,y,w):
    b.poly([(x+2,y-10),(x+w-2,y-13),(x+w,y-9),(x+2,y-6)],CLAY)
    b.poly([(x,y),(x+w,y-3),(x+w+1,y+1),(x+1,y+5)],YELLOW)
    for xx in (x+7,x+w-7):
        b.poly([(xx,y+3),(xx+3,y+3),(xx+5,y+20),(xx+2,y+20)],INK)


def dial(b,x,y,r):
    b.oval(x-r-1,y-r-1,2*r+2,2*r+2,INK)
    b.oval(x-r,y-r,2*r,2*r,CREAM,YELLOW,.8)
    for i in range(12):
        a=i*math.pi/6
        b.line([(x+(r-2)*math.sin(a),y+(r-2)*math.cos(a)),
                (x+(r-3.4)*math.sin(a),y+(r-3.4)*math.cos(a))],INK,.5)
    b.line([(x-r*.62,y),(x,y),(x+r*.08,y-r*.75)],INK,1.15)
    b.oval(x-.9,y-.9,1.8,1.8,CLAY)


def figure(b,x,y,size,child=False,arm=False,look_left=False):
    c=b.child(x,y,size)
    c.poly([(4,39),(10,39),(9,55),(5,56)],INK)
    c.poly([(13,39),(18,39),(21,54),(17,55)],INK)
    c.poly([(4,53),(9,53),(10,56),(1,56),(1,55)],CREAM)
    c.poly([(17,53),(21,53),(25,55),(25,56),(17,56)],CREAM)
    c.poly([(5,17),(14,15),(19,19),(23,42),(1,42)], BLUE if child else CLAY)
    c.poly([(5,18),(8,22),(10,40),(5,40)],TEAL if child else RED)
    face=[(6,5),(14,4),(16,8),(18,10),(15,11),(14,15),(9,16),(6,13)]
    c.poly([(22-xx,yy) for xx,yy in face] if look_left else face,YELLOW)
    c.oval(7.2 if look_left else 14,7.8,.85,.85,INK)
    if child:
        hood=[(4,18),(2,11),(4,3),(9,0),(14,1),(17,5),(10,5),(8,10),(8,15)]
        c.poly([(22-xx,yy) for xx,yy in hood] if look_left else hood,INK)
        c.poly([(6,16),(12,14),(18,16),(19,18),(10,19)],CREAM)
    else:
        c.poly([(3,6),(3,2),(11,0),(17,2),(17,5),(21,5),(21,6)],INK)
        c.line([(4,4),(16,3.6)],YELLOW,.6)
    if not arm:
        c.poly([(15,20),(18,18),(23,28),(20,30),(15,26)], TEAL if child else RED)
        c.oval(19,27,4.3,3.5,YELLOW)
    for yy in (23,27,31):
        c.oval(13,yy,.9,.9,CREAM)


def arc_umbrella(b,x,y,s):
    c=b.child(x,y,s)
    c.poly([(0,17),(4,10),(12,4),(20,1),(26,0),(34,2),(44,7),(50,14),(53,18),(46,16),(40,18),(33,15),(26,18),(20,15),(12,18),(6,16)],RED)
    c.poly([(4,12),(12,5),(24,1),(19,6),(15,15),(12,17),(7,15)],CLAY)
    c.line([(26,1),(32,8),(34,14)],CLAY,.65)
    c.line([(26,0),(26,-2)],INK,1)
    c.line([(26,18),(26,33),(24,35),(21,35),(20,33)],YELLOW,1.5)


def property_desk(b,x,y,scale=1):
    """The ledger, open cubbies, lost scarf and glove repeat at two scales."""
    c=b.child(x,y,scale)
    c.poly([(0,7),(51,1),(66,7),(11,15)],YELLOW)
    c.poly([(11,15),(66,7),(66,37),(11,46)],CLAY)
    c.poly([(0,7),(11,15),(11,46),(0,37)],RED)
    c.poly([(14,18),(61,12),(61,29),(14,36)],INK)
    c.poly([(36,15.3),(38,15.1),(38,32.6),(36,32.8)],CLAY)
    for xx,yy in ((3,37),(12,45),(61,37)):
        c.poly([(xx,yy),(xx+3,yy-.4),(xx+3,yy+5),(xx,yy+6)],INK)
    # Striped scarf draped over the left cubby; a lost yellow mitten in right.
    c.poly([(16,26),(22,22),(28,22),(31,26),(29,35),(28,41),(23,42),(25,29),(21,27),(18,30)],RED)
    for yy in (31,35,39):
        c.line([(24.3,yy),(28.9,yy-.7)],CREAM,.7)
    c.poly([(43,27),(42,23),(43,22),(46,24),(45,20),(46,18),(48,18),(50,21),(52,25),(51,29),(47,30)],YELLOW)
    # Open book with visible gutter, ruled paper and bright ribbon bookmark.
    c.poly([(10,5),(22,2),(31,4),(42,1.5),(51,3),(37,8),(30,8.5),(19,11)],PAPER)
    c.line([(30,4.1),(30,8.5)],CLAY,.7)
    c.line([(15,5.3),(21,4)],SEA,.45)
    c.line([(34,5.4),(41,3.6)],SEA,.45)
    c.poly([(27,6),(29,5.6),(29,11),(26,13)],RED)
    c.poly([(38,33),(59,30),(59,35.2),(38,38.2)],CREAM)
    # The sign is part of the pictured object; its inscription stays legible
    # on the full-size second card. Use PyMuPDF's embedded CJK face.
    if scale>.7:
        face=fitz.Font(fontname="cjk")
        c.page.insert_font(fontname="DeskHan",fontbuffer=face.buffer)
        c.page.insert_text(c.xy(40,35.6),"失物柜",fontname="DeskHan",
                           fontsize=3.2*c.s*MM,color=rgb(INK))

def wet_print(b,x,y,s=1,flip=False):
    """Separated toe pad and heel. Alternate sides as a person walking."""
    c=b.child(x,y,s)
    toe=[(0,2),(1,0),(6,0),(10,1),(12,3),(11,5),(8,6),(3,5)]
    heel=[(-5,2),(-2,1),(-1,2),(-1,5),(-4,5),(-6,4)]
    def tilted(points):
        return [(xx,(-yy if flip else yy)-xx*.21) for xx,yy in points]
    c.poly(tilted(toe),WATER)
    c.poly(tilted(heel),WATER)
    c.line(tilted([(3,1),(8,1.4)]),GLINT,.65)


def ripple(b,x,y,w,h):
    # Leave the lower left of the ring open, as rain disturbs the surface.
    b.oval(x,y,w,h,WATER,GLINT,.65)
    b.oval(x+w*.28,y+h*.30,w*.43,h*.36,WATER,CREAM,.53)
    b.line([(x+w*.08,y+h*.79),(x+w*.27,y+h*.91)],WATER,1.1)


def scene(b,n):
    backdrop(b,n)
    if n==1:
        b.poly([(151,23),(222,20),(222,98),(150,103)],TEAL)
        b.poly([(156,29),(213,27),(213,64),(156,66)],YELLOW)
        for x in (170,190,207): b.rect(x,28,1.4,38,INK)
        b.line([(157,48),(212,45)],INK,1.4)
        dial(b,128,39,15)
        figure(b,158,61,1.22)
        b.line([(0,32),(34,32),(38,27)],YELLOW,1.7)
        b.line([(38,20),(38,31)],CREAM,1)
        b.poly([(31,39),(34,35),(35,29),(38,26),(41,30),(42,35),(46,39)],YELLOW,INK,.7)
        b.oval(36,39,4,3,CLAY)
        bench(b,51,93,63)
        property_desk(b,201,87,.55)
    if n==2:
        b.poly([(0,43),(60,40),(60,77),(0,84)],TEAL)
        b.oval(20,26,13,13,INK,YELLOW,1)
        b.oval(24.5,30.5,4,4,CLAY)
        b.line([(26,32),(85,32)],YELLOW,1.7)
        b.line([(26,32),(18,52),(17,57)],YELLOW,1.5)
        b.poly([(16,54),(20,55),(20,58),(17,62),(15,61),(14,58)],CLAY,CREAM,.55)
        property_desk(b,153,64)
        # Water occupies a broad, irregular silhouette on either side
        # of the edge. A falling drop and two ring ripples locate the puddle.
        b.poly([(0,103),(15,102),(22,101),(35,102),(48,100),(55,101),(48,104),
                (59,104),(69,107),(63,111),(50,112),(45,115),(28,114),(14,117),(0,116)],INK)
        b.poly([(0,105),(14,104),(20,103),(36,104),(49,102),(53,103),(45,106),
                (58,106),(65,108),(59,110),(48,110),(43,113),(27,112),(14,115),(0,114)],WATER)
        b.line([(0,108),(8,108),(15,107)],CREAM,1.4)
        ripple(b,21,106,22,5)
        ripple(b,50,106,10,2.8)
        b.poly([(31,96),(32,100),(32,102),(30,103),(29,102),(29,100)],GLINT)
        b.line([(31,94),(32,90)],GLINT,.6)
        for x,y in [(91,105),(102,104),(116,101),(128,100)]:
            b.oval(x,y,4,1.7,MIST)
    if n==3:
        bench(b,11,84,147)
        # Horizontal folded umbrella, its crook intentionally open at the trim.
        b.line([(0,73),(5,76),(11,76),(15,73),(15,69),(17,67),(27,67)],YELLOW,2.6)
        b.line([(24,67),(38,67)],CREAM,1.35)
        b.poly([(29,67),(38,62),(73,61),(99,63),(117,65),(130,66),(118,69),(75,73),(40,72)],RED)
        b.poly([(39,64),(82,63),(112,66),(55,68)],CLAY)
        b.poly([(64,62),(72,62),(76,70),(68,71)],CREAM)
        for x in (67,70,73): b.line([(x,64),(x+1,69)],RED,.5)
        b.line([(66,66),(73,65)],RED,.5)
        b.line([(126,66),(134,66)],CREAM,.95)
        wet_print(b,17,124,.69)
        wet_print(b,33,119,.78,True)
        wet_print(b,49,116,.86)
        wet_print(b,66,111,.91,True)
        b.poly([(73,110),(79,105),(88,104),(94,102),(107,103),(112,106),(109,112),
                (97,116),(83,114),(71,114)],INK)
        b.poly([(75,111),(80,107),(89,106),(95,104),(106,105),(110,107),(107,111),
                (96,114),(85,112),(73,113)],WATER)
        b.line([(79,110),(87,109),(96,108),(108,108)],CREAM,1.4)
        b.line([(85,112),(90,111.7)],GLINT,.7)
        # Suspended caged station lamp. Its chain, roof and square panes
        # distinguish a fixture from the concealed young passenger.
        b.line([(181,10),(181,28)],CREAM,1.05)
        b.oval(178.5,25.5,5,6,DEEP,CREAM,.75)
        b.poly([(167,40),(171,36),(178,33),(179,30),(184,30),(186,33),(193,35),(198,39)],INK)
        b.line([(168,40),(197,39)],MIST,1.0)
        b.poly([(171,41),(194,40),(191,63),(186,69),(178,70),(173,64)],INK)
        b.poly([(174,43),(190.5,42),(188,61),(184,65),(179,65),(176,61)],YELLOW)
        b.line([(182,43),(183,65)],INK,1.15)
        b.line([(175,54),(189,53)],INK,1)
        b.line([(176,65),(189,64)],MIST,1.0)
    if n==4:
        figure(b,143,39,1.5,True,True,look_left=True)
        # A bent elbow remains on the left side of the half pull. The
        # shoulder and face stay concealed until the card moves farther.
        b.poly([(152,66),(157,72),(143,80),(101,94),(92,94),(87,90),(88,84),(101,75),(107,77),(106,82),(100,87),(139,72)],BLUE)
        b.line([(94,90),(102,85),(116,81)],MIST,1)
        b.poly([(99,76),(104,72),(111,78),(107,83)],CREAM)
        b.poly([(104,72),(110,68),(114,68),(120,69),(123,71),(122,73),(118,72),(124,74),(123,76),(117,75),(121,77),(118,78),(113,77),(110,79)],YELLOW)
        b.line([(114,72),(120,74)],CLAY,.5)
        # A low counter supports the same ledger (ruled pages, red bookmark).
        b.poly([(0,109),(48,99),(58,107),(58,112),(0,124)],CLAY)
        b.poly([(4,120),(8,119),(8,126),(4,127)],INK)
        b.poly([(51,111),(55,110),(55,119),(51,120)],INK)
        b.poly([(0,96),(18,93),(32,95),(49,92),(57,109),(36,112),(25,111),(0,117)],CREAM)
        b.line([(0,108),(19,104),(23,104)],CLAY,.8)
        b.line([(30,97),(34,110)],CLAY,.6)
        b.poly([(29,103),(31,102.5),(34,113),(32,112),(30,115)],RED)
        for x in (35,39,43): b.line([(x,99),(x+5,98)],SEA,.5)
        bench(b,177,91,49)
    if n==5:
        b.poly([(0,85),(185,69),(240,85),(240,144),(0,144)],CLAY)
        b.poly([(16,98),(173,83),(224,96),(219,127),(59,141)],CREAM)
        for j in range(3):
            b.line([(55,108+j*7),(197,94+j*7)],MIST,.6)
        b.poly([(0,59),(54,71),(83,77),(79,94),(41,90),(0,77)],BLUE)
        b.poly([(73,78),(90,76),(105,81),(113,86),(111,91),(102,89),(105,93),(99,97),(89,94),(82,95),(75,92)],INK)
        b.poly([(90,78),(94,76),(154,105),(161,109),(153,109)],YELLOW,INK,.6)
        b.poly([(153,105),(161,109),(154,109)],INK)
        b.line([(98,80),(148,104)],CREAM,.6)
    if n==6:
        b.poly([(164,30),(221,28),(221,81),(164,88)],INK)
        b.poly([(171,39),(213,36),(213,70),(171,76)],YELLOW)
        b.line([(191,38),(191,72)],INK,1.5)
        b.line([(171,58),(213,53)],INK,1.5)
        b.poly([(171,77),(213,71),(189,108),(122,119)],SEA)
        figure(b,67,67,.93)
        figure(b,88,78,.74,True)
        arc_umbrella(b,52,46,1.17)
        b.poly([(88,52),(93,54),(95,60),(89,59)],CREAM)
        b.line([(90,53),(92,59)],RED,.45)
        b.line([(92,54),(94,59.5)],RED,.45)
        b.line([(89,56),(93.4,57)],RED,.45)
        for x,y in [(82,123),(96,120),(109,123),(119,120)]:
            b.oval(x,y,5,1.8,MIST)
