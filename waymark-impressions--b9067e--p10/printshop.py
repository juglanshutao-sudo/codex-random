"""Typeset the two printable A4 books with ReportLab. All art is original vector work."""
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from marsh import ( BRASSES, BRIDGES, CLUES, COLORS, FIXTURES, FULL, LAYERS, NAMES,
                   POCKETS, RAW_TURNS, REVERSE_CUTS, START, WAYBILLS, composite, rotate, rotate_cell,
                   route_rows)

ROOT = Path(__file__).resolve().parent
W, H = A4
INK, BLUE, RED, MUTE = "#192f35", "#265c68", "#923d2e", "#4a6164"
PALE, MIST, SAND = "#eaf2f1", "#b6ccce", "#f3ecdd"
SERIF, ITAL, SANS, BOLD, MONO = "Times-Roman", "Times-Italic", "Helvetica", "Helvetica-Bold", "Courier"


class Press:
    def __init__(self, path, title, kind):
        self.c = Canvas(str(path), pagesize=A4, pageCompression=1, invariant=1)
        self.c.setTitle(title)
        self.c.setAuthor("Saltworks Field Press")
        self.kind = kind
        self.num = 0

    def text(self, x, y, s, font=SANS, size=11, color=INK, align="left"):
        self.c.setFont(font, size)
        self.c.setFillColor(HexColor(color))
        getattr(self.c, {"left": "drawString", "right": "drawRightString", "center": "drawCentredString"}[align])(x, H-y, s)

    def para(self, x, y, s, width, size=11, lead=15, font=SANS, color=INK):
        for line in simpleSplit(s, font, size, width):
            self.text(x, y, line, font, size, color)
            y += lead
        return y

    def line(self, x1, y1, x2, y2, color=INK, width=1):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(width)
        self.c.line(x1, H-y1, x2, H-y2)

    def rect(self, x, y, w, h, fill=None, stroke=None, sw=1):
        self.c.setLineWidth(sw)
        if fill: self.c.setFillColor(HexColor(fill))
        if stroke: self.c.setStrokeColor(HexColor(stroke))
        self.c.rect(x, H-y-h, w, h, fill=int(bool(fill)), stroke=int(bool(stroke)))

    def poly(self, pts, fill, stroke=None, sw=1):
        p = self.c.beginPath()
        p.moveTo(pts[0][0], H-pts[0][1])
        for x, y in pts[1:]: p.lineTo(x, H-y)
        p.close()
        self.c.setFillColor(HexColor(fill))
        if stroke: self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(sw)
        self.c.drawPath(p, fill=1, stroke=int(bool(stroke)))

    def circ(self, x, y, r, fill=None, stroke=None, sw=1):
        if fill: self.c.setFillColor(HexColor(fill))
        if stroke: self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(sw)
        self.c.circle(x, H-y, r, fill=int(bool(fill)), stroke=int(bool(stroke)))

    def page(self, section, title=None, sub=None):
        self.num += 1
        self.text(42, 34, "SALTWORKS   /   FIELD PRESS", BOLD, 8, BLUE)
        self.text(W-42, 34, self.kind + "   /   " + section.upper(), MONO, 8, BLUE, "right")
        self.line(42, 44, W-42, 44, BLUE, 1.3)
        self.line(42, 797, W-42, 797, MIST)
        self.text(42, 814, "LOW REACH SALTERNS   /   KEEPER'S SURVEY", MONO, 8, MUTE)
        self.text(W-42, 814, str(self.num).zfill(2), BOLD, 10, BLUE, "right")
        if title:
            self.text(42, 91, title, SERIF, 35)
        if sub:
            self.para(43, 117, sub, 499, 11, 15)

    def end(self):
        self.c.showPage()


def coast(p, x, y, w, h):
    """An engraved perspective of an abandoned viaduct and salt pans."""
    p.rect(x, y, w, h, SAND)
    def pt(u, v): return (x+u*w, y+v*h)
    def ln(a, b, c, d, col, pen=1): p.line(*pt(a, b), *pt(c, d), col, pen)
    def shape(arr, col): p.poly([pt(a,b) for a,b in arr], col)
    p.circ(*pt(.77,.25), h*.11, "#c08054")
    shape([(0,.52),(.15,.43),(.3,.5),(.46,.37),(.58,.42),(.69,.32),(.81,.43),(.92,.36),(1,.40),(1,.65),(0,.65)],"#acc2bc")
    shape([(0,.62),(.16,.54),(.27,.58),(.42,.51),(.58,.58),(.76,.50),(.88,.52),(1,.47),(1,.67),(0,.67)],"#789a95")
    shape([(0,.65),(1,.53),(1,1),(0,1)],"#c4d8d4")
    for i in range(23):
        u=(i*.173)%1
        v=.67+.305*((i*7)%23)/23
        ln(u,v,min(1,u+.034+(i%5)*.018),v-.003, "#789a95",.65)
    for slope in [(.10,.57),(.39,.62),(.94,.70)]:
        ln(slope[0],1,slope[1],.57, "#587c77", 3)
    for sy in [.72,.84,.97]:
        ln(0,sy+.03,1,sy-.05,"#f6efdd",2.5)
    # Recurring timber piers shrink towards the horizon line.
    for i in range(9):
        u=.055+i*.086
        top=.45-.09*u
        bottom=.91-.42*u
        width=.032-.019*u
        shape([(u,top),(u+width,top),(u+width*.75,bottom),(u+.004,bottom+.004)],INK)
        ln(u+width*.4,top+.04,u+width*.38,bottom-.02,"#91ada4",.8)
        if i < 8:
            ln(u+width,top+.06,u+.085,bottom-.10,INK,3-i*.16)
            ln(u+width,bottom-.10,u+.085,top+.05,INK,2-i*.09)
    shape([(0,.44),(.81,.36),(.81,.389),(0,.49)],INK)
    ln(0,.373,.81,.325,INK,2.4)
    for i in range(16):
        u=i*.052
        ln(u,.373-.059*u,u,.448-.096*u,INK,1.6)
    # Slender measuring flag at the end of the bridge.
    ln(.74,.345,.74,.16,INK,2)
    shape([(.74,.16),(.80,.18),(.74,.23)],RED)
    p.rect(x,y,w,h,None,INK,.7)


def stamp(p, x, y, u, cells, *, style=None, corners=False, turn=0, grid=True):
    """x,y are the top left of the 9x9 body; the frame is always square."""
    side = 9*u
    if corners:
        p.rect(x-u, y-u, 11*u, 11*u, None, INK, .65)
    if grid:
        for i in range(10):
            p.line(x+i*u,y,x+i*u,y+side,MIST,.35)
            p.line(x,y+i*u,x+side,y+i*u,MIST,.35)
    for cx, cy in sorted(cells):
        xx, yy = x+cx*u, y+cy*u
        cell_style = (next(i for i, layer in enumerate(LAYERS) if (cx, cy) in layer)
                      if style == "composite" else style)
        color = INK if cell_style is None else COLORS[cell_style]
        p.rect(xx+.25, yy+.25, u-.5, u-.5, color)
        if cell_style == 0:
            p.line(xx+.27*u,yy+.72*u,xx+.72*u,yy+.27*u,"#ffffff",.85)
            p.line(xx+.27*u,yy+.27*u,xx+.72*u,yy+.72*u,"#ffffff",.85)
        elif cell_style == 1:
            for offset in (.38, .62):
                p.line(xx+.24*u,yy+offset*u,xx+.76*u,yy+offset*u,"#ffffff",.85)
        elif cell_style == 2:
            p.circ(xx+.5*u,yy+.5*u,.12*u,"#ffffff")
        elif cell_style == 3:
            p.circ(xx+.5*u, yy+.5*u, .22*u, None, "#ffffff", .85)
    if corners:
        for marker, cell in (("triangle",(0,0)),("ring",(8,0))):
            col, row = rotate_cell(cell, turn)
            xx = x+(-.49 if col==0 else 9.49)*u
            yy = y+(-.49 if row==0 else 9.49)*u
            if marker == "ring": p.circ(xx,yy,.22*u,None,INK,1.3)
            else:
                k=.27*u
                points = []
                for dx, dy in ((0,-k),(k,k),(-k,k)):
                    for _ in range(turn % 4):
                        dx, dy = -dy, dx
                    points.append((xx+dx, yy+dy))
                p.poly(points,INK)


def guide_cover(p):
    p.page("departure")
    p.text(41, 109, "The fifth impression", SERIF, 53)
    p.text(44, 136, "A letterbox walk through the abandoned salt pans of Low Reach", ITAL, 16, BLUE)
    coast(p, 42, 159, W-84, 208)
    p.para(43, 399, "Last tide, the keeper left four waybills in the weigh house. Each box holds a patch of a bridge-maker's seal. Collect the four impressions and find the box that never appeared on the survey.", 504, 14, 18, SERIF)
    p.text(43, 479, "Set out from B2", SERIF, 24)
    steps = [
        ("01", "Lay out the field book", "Print its six A4 pages single-sided at the same scale. Use a pencil and a token. Cut stamps only if you want to trace them. Keep the separate keeper's key closed."),
        ("02", "Read the land", "Put your token on B2 on page 2. Each line between neighboring posts is one length. Page 3 lists what faces you before each crossing. Read the first waybill on page 4."),
        ("03", "Leave an impression", "Record both legs and the fixture on your waybill. Claim that numbered stamp on page 6. Begin the next waybill where you stopped. You may retrace any walk."),
        ("04", "Find the unlisted box", "Register the stamps on the press bed on page 4. Compare your print with page 5, then walk the matching crossing on the map. Read the far-foot cut, choose its crew pocket on page 3 and complete your closing entry."),
    ]
    y=512
    for n,title,body in steps:
        p.text(43,y,n,MONO,11,RED)
        p.text(75,y,title,BOLD,12)
        p.para(75,y+17,body,467,10.5,14)
        y+=64
    p.end()


# Seven-column engravings are shared by the actual survey faces and the map legend.
CUT_GLYPHS = {
    "cup":   (".......","#.....#","#.....#",".#...#.","..###..","...#...",".#####."),
    "eye":   (".......","..###..",".#...#.","#..#..#",".#...#.","..###..","......."),
    "fork":  ("#..#..#","#..#..#",".#.#.#.","..###..","...#...","...#...","...#..."),
    "loop":  ("..###..",".#...#.","#.....#","#.....#","#.....#",".#...#.","..###.."),
    "nick":  (".......",".......","#.....#",".#...#.","..#.#..","...#...","......."),
    "reed":  (".....##","....##.","...#...","##.#...",".###...","...#...","...#..."),
    "shell": ("..###..",".#.#.#.","#..#..#","#.###.#",".#.#.#.","..###..","..###.."),
    "star":  ("...#...","...#...","#######",".#####.","..###..",".##.##.","#.....#"),
    "tooth": (".......","##...##","#.#.#.#","#..#..#","#.....#","#######","......."),
    "wheel": ("..###..",".#.#.#.","#..#..#","#######","#..#..#",".#.#.#.","..###.."),
}


def cut_glyph(p, x, y, name):
    # The white field keeps colored pan wash and path rules out of the carving.
    p.rect(x-8, y-8, 16, 16, "#ffffff", MUTE, .45)
    for row, bits in enumerate(CUT_GLYPHS[name]):
        for col, bit in enumerate(bits):
            if bit == "#":
                p.rect(x+(col-3.5)*1.65, y+(row-3.5)*1.65, 1.65, 1.65, INK)


def footprint_positions(a, b):
    def post(site):
        return 82+(ord(site[0])-65)*107, 195+(int(site[1])-1)*89
    x1,y1=post(a); x2,y2=post(b)
    dx,dy=(x2-x1)/107,(y2-y1)/89
    return (x1+dx*24,y1+dy*24), (x2-dx*24,y2-dy*24)


def map_page(p):
    p.page("grounds", "The pan survey", "Letters run west to east. Row 1 is north. Move along the ruled causeways between neighboring posts. All crossings are level.")
    x0,y0,gx,gy=82,195,107,89
    point=lambda col,row:(x0+col*gx,y0+row*gy)
    for row in range(5):
        for col in range(4):
            x,y=point(col,row)
            pal=(PALE,"#e7ebdf","#eee8d9","#dce9e6")[(row*7+col)%4]
            p.rect(x+4,y+4,gx-8,gy-8,pal)
            for j in range(4):
                xx=x+14+(col*9+row*7+j*12)%44
                yy=y+18+j*13
                p.line(xx,yy,xx+18+j%3*5,yy-.8,"#b7c9be",.6)
    for row in range(6):
        x,y=point(0,row)
        p.line(x,y,x+4*gx,y,"#849c96",2.2)
    for col in range(5):
        x,y=point(col,0)
        p.line(x,y,x,y+5*gy,"#849c96",2.2)
    pos=lambda s:point(ord(s[0])-65,int(s[1])-1)
    for a,b,name,_,_ in BRIDGES:
        x1,y1=pos(a); x2,y2=pos(b)
        mx,my=(x1+x2)/2,(y1+y2)/2
        horiz=y1==y2
        if horiz:
            for dy in (-3.5,3.5):p.line(mx-15,my+dy,mx+15,my+dy,BLUE,1.5)
            p.text(mx,my-8,name,BOLD,8,BLUE,"center")
        else:
            for dx in (-3.5,3.5):p.line(mx+dx,my-12,mx+dx,my+12,BLUE,1.5)
            p.text(mx+7,my+3,name,BOLD,8,BLUE)
    for row in range(6):
        for col in range(5):
            site=f"{chr(65+col)}{row+1}"
            x,y=point(col,row)
            p.rect(x-12,y-9,24,18, RED if site==START else "#ffffff",RED if site==START else INK,.8)
            p.text(x,y+3.4,site,BOLD,9.4,"#ffffff" if site==START else INK,"center")
            if site in FIXTURES:
                width=p.c.stringWidth(FIXTURES[site],ITAL,10)+7
                p.rect(x-width/2,y+11,width,12,"#ffffff")
                p.text(x,y+20,FIXTURES[site],ITAL,10,INK,"center")
    for i,(a,b,cut,_) in enumerate(BRASSES):
        near,far=footprint_positions(a,b)
        cut_glyph(p,*near,REVERSE_CUTS[i])
        cut_glyph(p,*far,cut)
    p.text(43,676,"Read the far foot",SERIF,19)
    p.para(43,697,"Post labels name fixtures; an unlabelled post is bare. On the last walk, follow the chosen crossing with your token. Read the small carving nearest the post you arrive at. Identify it here.",508,10.6,14)
    for i,name in enumerate(sorted(CUT_GLYPHS)):
        x,y=52+(i%5)*104,742+(i//5)*27
        cut_glyph(p,x,y,name)
        p.text(x+14,y+3.5,name,SANS,10)
    p.end()


def registry(p):
    p.page("crossing index", "Two faces of a bridge", "Stand at the first post named above a column of text. Read the entry stone before you cross. The other face is visible when you walk back.")
    p.text(43,167,"BRIDGE",BOLD,9,BLUE)
    p.text(170,167,"OUTWARD / ENTRY MARK",BOLD,9,BLUE)
    p.text(360,167,"RETURN / ENTRY MARK",BOLD,9,BLUE)
    y=188
    for i,(a,b,name,ab,ba) in enumerate(sorted(BRIDGES,key=lambda r:(r[2],r[0],r[1]))):
        if i%3==0: p.line(42,y-5,W-42,y-5,MIST,.9)
        p.text(43,y+13,name,SERIF,15)
        p.text(170,y+13,f"{a} to {b}  /  {ab}",MONO,11)
        p.text(360,y+13,f"{b} to {a}  /  {ba}",MONO,11)
        y+=34
    p.text(43,621,"Practice at the map margin",SERIF,19)
    p.para(43,642,"Enter E4 from E5. You face north, so left points west to D4. Walking back into E5, you face south; left now points east, off the survey.",506,10.7,14)
    p.rect(42,685,W-84,95,PALE)
    p.text(55,708,"The three crew pockets",SERIF,18,BLUE)
    p.para(55,726,"Each bridge foot has three pockets. Lift the one belonging to the crew that cut its mark.",483,10,13)
    for j,(crew,marks) in enumerate(POCKETS.items()):
        x=55+j*165
        p.text(x,750,crew.upper(),BOLD,9,BLUE)
        p.text(x,766,", ".join(marks),SANS,9.5)
    p.end()


def waybills(p):
    p.page("field log", "Four keeper's waybills", "Begin at B2. For every find, record start, crossing, finish and fixture. The finish becomes the next start. If a detail disagrees, walk your token back.")
    for i,story in enumerate(WAYBILLS):
        x,y=43,165+i*88
        p.line(x,y-8,W-42,y-8,MIST,.8)
        p.text(x,y+13,str(i+1).zfill(2),MONO,15,RED)
        p.para(x+37,y+9,story,463,11.2,14)
        p.text(x+37,y+54,"FROM _______   VIA _______   TO _______   FIXTURE __________________",MONO,9,MUTE)
    p.line(42,514,W-42,514,BLUE,1.1)
    p.text(43,547,"The press bed",SERIF,24)
    p.para(43,571,"Use stamps 1 to 4 from page 6. Turn each square until its triangle is at the upper left and its ring at the upper right. Keep the printed side facing you.",292,11,16)
    p.para(43,633,"With plain paper, rotate each slip and copy its filled squares into this bed. Or trace four layers on thin paper, including both corner marks, then stack them against a window. Every inked cell counts once.",292,11,16)
    p.text(43,731,"Closing entry",BOLD,11)
    p.text(43,750,"WALK _______________________________________",MONO,9)
    p.text(43,769,"FAR-FOOT CUT ____________   CREW POCKET ____________",MONO,9)
    stamp(p,382,568,14,set(),corners=True)
    p.end()


def candidates(p):
    p.page("brass index", "Five bridge rubbings", "The keeper catalogued the brass plates upright. Match every filled and empty square. Choose the matching approach. Return to the map on page 2 for the last walk.")
    for i,(a,b,cut,art) in enumerate(BRASSES):
        x,y=43+(i%2)*263,161+(i//2)*199
        p.line(x,y,x+242,y,MIST)
        p.text(x,y+26,f"{a} to {b}",SERIF,21)
        stamp(p,x+48,y+43,13.5,art)
    x,y=306,559
    p.line(x,y,x+242,y,MIST)
    p.text(x,y+28,"Walk it back",SERIF,20)
    p.para(x,y+54,"From the last stamped post use any connected paths to the first post of the matching approach. Cross it in the order shown. Read the carving nearest your arrival post on the map. Use the pocket register on page 3. Record your walk, the cut and the crew before opening the key.",230,11,16)
    p.end()


def slips(p):
    p.page("cut sheet", "The four loose stamps", "Take one square after each find. Cut on its outer rule or copy the square onto tracing paper. Keep its name and number in your log. All four squares fit the bed on page 4.")
    for i in range(4):
        x,y=65+(i%2)*262,174+(i//2)*263
        p.text(x,y+12,f"0{i+1}  /  {NAMES[i]}",SERIF,22,COLORS[i])
        p.text(x,y+31,["CROSS","DOUBLE BAR","DOT","RING"][i],MONO,8,MUTE)
        stamp(p,x+19,y+65,14,rotate(LAYERS[i],RAW_TURNS[i]),style=i,corners=True,turn=RAW_TURNS[i])
    p.line(44,735,44+50/25.4*72,735,INK,1)
    for xx in (44,44+50/25.4*72):p.line(xx,730,xx,740,INK)
    p.text(44,758,"50 mm at actual size",MONO,9)
    p.para(258,736,"If your printer rescales pages, use the same setting for both stamps and bed.",275,10,14)
    p.end()


def key(p):
    p.page("solutions", "Keeper's answer book", "Open after the final walk, or consult just the waybill that has stopped you. Each row below is one possible named crossing and its required turn.")
    start=START
    for i,clue in enumerate(CLUES):
        x,y=43,162+i*143
        name,mark,hand,goal=clue
        p.text(x,y,f"0{i+1}   {name} / {NAMES[i]}",SERIF,21,BLUE)
        p.text(x,y+21,f"Enter at {start}, see {mark}, turn {hand}, finish at {goal}.",ITAL,12)
        for j,r in enumerate(route_rows(start,clue)):
            passes=r['face_ok'] and r['goal_ok']
            details=f"{r['face']} on entry; {r['fixture']} at finish"
            if not r['face_ok']: details+=f" (reverse face: {r['reverse']})"
            p.text(x,y+42+j*17,f"{start} > {r['via']} > {r['end']}",MONO,10)
            p.text(x+110,y+42+j*17,details,SANS,10)
            p.text(W-44,y+42+j*17,"STAMP" if passes else "PASS",BOLD,9,BLUE if passes else MUTE,"right")
            if passes: winner=r['end']
        start=winner
    p.para(43,756,"For each waybill, three named bridges leave the start. Two show the engraved mark on entry. Of those two, only one relative turn reaches the specified fixture.",499,10.5,14)
    p.end()
    p.page("last box", "Beneath the bridge foot", "From D4, one valid return is D4 > D3 > C3 > C2 > D2. The final crossing faces east. The carving beside D2 is a tooth. The register names the raker. The star at C2 belongs to the porter and faces the return approach.")
    p.text(43,175,"Correct register",SERIF,23)
    p.text(315,175,"One wrong turn",SERIF,23)
    stamp(p,64,210,15,FULL,corners=True,style="composite")
    stamp(p,336,210,15,composite((1,0,0,0)),corners=True)
    p.para(43,390,"Turn the four printed slips clockwise by 3, 1, 2 and 0 quarter-turns. The joined image shows a two-bay trestle, a flagstaff and four foundation teeth.",241,11,15)
    p.para(315,390,"Here Rack is an extra quarter-turn clockwise. The displaced cells break the outline of the deck and alter the foundation. No brass carries this carving.",239,11,15)
    p.line(42,470,W-42,470,MIST)
    p.text(43,505,"Distinguishing cuts",SERIF,23)
    p.para(43,529,"Columns run A to I; rows run 1 to 9 from the top of the stamp. The five bridge plates all carry four foundation teeth. Each chooses four of five positions along the bottom row. The registered print has teeth at A9, E9, G9 and I9.",500,11,16)
    for i,txt in enumerate(["A2 to A1 sets its first tooth at C9 instead of A9.", "E4 to E3 exchanges E9 for C9.",
                            "E6 to E5 exchanges G9 for C9.", "A6 to B6 exchanges I9 for C9."]):
        p.text(44,581+i*21,txt,SANS,11)
    p.rect(42,683,W-84,93,PALE)
    # The bonus box's own collectible seal: sun, horizon and a salt pan in relief.
    p.circ(91,729,31,BLUE)
    p.circ(91,720,7,PALE)
    for yy,half in [(728,22),(733,19),(738,15),(743,11)]:
        p.line(91-half,yy,91+half,yy,PALE,1.6)
    p.text(139,711,"The keeper's fifth stamp",SERIF,18,BLUE)
    p.para(139,737,"Inside the raker's pocket: a sun above a salt pan. For the hands that lifted the last pan. Leave your own mark beside theirs.",386,12.5,16,ITAL)
    p.end()


def main():
    out=ROOT/"print"
    out.mkdir(exist_ok=True)
    p=Press(out/"field-book.pdf","The Fifth Impression - player field book","FIELD BOOK")
    for draw in (guide_cover,map_page,registry,waybills,candidates,slips): draw(p)
    p.c.save()
    p=Press(out/"keepers-key.pdf","The Fifth Impression - keeper's answer book","KEEPER'S KEY")
    key(p)
    p.c.save()


if __name__=="__main__":
    main()
