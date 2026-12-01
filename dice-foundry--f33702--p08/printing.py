"""Original A4 cube net and equal-size draw tiles. Coordinates in millimetres."""
from html import escape

INK = (0.10, 0.15, 0.18)
BLUE = (0.10, 0.30, 0.45)
LIGHT = (0.86, 0.89, 0.91)
CELLS = [(0, 1), (1, 1), (2, 1), (3, 1), (1, 0), (1, 2)]
# Boundary edge names start with the cell number and name its side clockwise.
# The first edge in each pair carries a folding flap.
SEAMS = [((4,0),(3,0)), ((4,1),(2,0)), ((4,3),(0,0)),
         ((5,1),(2,2)), ((5,2),(3,2)), ((5,3),(0,2)), ((3,1),(0,3))]


class Sheet:
    def __init__(self):
        self.items = []

    def line(self, points, role="cut", width=.36, dashed=False, color=INK):
        self.items.append(("line", points, role, width, dashed, color))

    def text(self, x, y, value, size=3.3, role="note", bold=False, color=INK):
        self.items.append(("text", x, y, str(value), size, role, bold, color))

    def svg(self):
        out = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
               '<title>Dice Foundry printable workshop sheet</title>']
        def hexcolor(rgb):
            return '#' + ''.join(f'{round(c*255):02x}' for c in rgb)
        for kind, *args in self.items:
            if kind == "line":
                points, role, width, dashed, color = args
                dash = ' stroke-dasharray="1.5 1.1"' if dashed else ''
                pts = ' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
                out.append(f'<polyline class="{role}" points="{pts}" fill="none" stroke="{hexcolor(color)}" stroke-width="{width}"{dash}/>')
            else:
                x, y, value, size, role, bold, color = args
                weight = 'bold' if bold else 'normal'
                out.append(f'<text class="{role}" x="{x:.2f}" y="{y:.2f}" fill="{hexcolor(color)}" font-family="Helvetica,Arial,sans-serif" font-size="{size}" font-weight="{weight}">{escape(value)}</text>')
        return '\n'.join([*out,'</svg>'])+'\n'

    def pdf_commands(self):
        # PDF's untransformed coordinate system uses points measured from the bottom.
        k = 72 / 25.4
        def pt(x, y):
            return f'{x*k:.3f} {(297-y)*k:.3f}'
        stream = []
        for kind, *args in self.items:
            if kind == "line":
                points, role, width, dashed, color = args
                stream.append(' '.join(map(str,color))+' RG')
                stream.append(('[4.252 3.118] 0 d' if dashed else '[] 0 d') + f' {width*k:.3f} w')
                stream += [pt(x,y)+(' m' if i==0 else ' l') for i,(x,y) in enumerate(points)]
                stream.append('S')
            else:
                x, y, value, size, role, bold, color = args
                safe = value.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')
                font = '/FB' if bold else '/FR'
                stream.append(' '.join(map(str,color))+' rg')
                stream.append(f'BT {font} {size*k:.3f} Tf {pt(x,y)} Td ({safe}) Tj ET')
        return ('\n'.join(stream)+'\n').encode('ascii')


def cube(page, die_number, faces):
    s, x0, y0 = 27, 36, 62
    sides = [(0,-1),(1,0),(0,1),(-1,0)]
    seams = {edge:(chr(65+i), j==0) for i,pair in enumerate(SEAMS) for j,edge in enumerate(pair)}
    for i, ((cx,cy), number) in enumerate(zip(CELLS, faces)):
        x,y = x0+s*cx, y0+s*cy
        corners = [(x,y),(x+s,y),(x+s,y+s),(x,y+s)]
        page.text(x+2,y+4,f"D{die_number}-{i+1:02}",2.2,role="face-index",color=BLUE)
        page.text(x+2,y+19,number,8.8,role="face-value",bold=True)
        page.line([(x+2,y+20.5),(x+8,y+20.5)], "orientation", .32, color=BLUE)
        for d,(nx,ny) in enumerate(sides):
            a,b = corners[d],corners[(d+1)%4]
            if (cx+nx,cy+ny) in CELLS:
                if d in (1,2):
                    page.line([a,b], "face-fold", .25, True, BLUE)
                continue
            letter, tab = seams[i,d]
            mx,my = (a[0]+b[0])/2, (a[1]+b[1])/2
            if tab:
                # The inset ends leave clearance where several flaps meet at one corner.
                ux,uy = (b[0]-a[0])/s, (b[1]-a[1])/s
                page.line([a,(a[0]+4*ux+5*nx,a[1]+4*uy+5*ny),
                           (b[0]-4*ux+5*nx,b[1]-4*uy+5*ny),b])
                page.line([a,b], "tab-fold", .25, True, BLUE)
                page.text(mx+2.6*nx-.8,my+2.6*ny+.8,letter,2.1,role="seam")
            else:
                page.line([a,b])
                page.text(mx-2.2*nx-.8,my-2.2*ny+.8,letter,2.1,role="seam")


def tokens(page, die_number, faces):
    for i,v in enumerate(faces):
        x,y = 20+(i%5)*25, 61+(i//5)*23
        page.line([(x,y),(x+20,y),(x+20,y+20),(x,y+20),(x,y)], "tile-cut")
        page.text(x+2,y+5,f'D{die_number}-{i+1:02}',2.7,role='face-index',color=BLUE)
        page.text(x+2,y+15,v,6.6,role="face-value",bold=True)


def sheets(spec, faces, audit):
    pages = []
    for i,(name,size) in enumerate(spec["sizes"].items(),1):
        page = Sheet()
        page.text(16,17,"DICE FOUNDRY",4,bold=True,color=BLUE)
        page.text(158,17,f"TABLE KIT   {i:02} / {len(faces):02}",3.2,color=BLUE)
        page.line([(16,22),(194,22)], width=.6)
        page.text(16,37,name,10.2,bold=True)
        paper_cube = size == 6
        page.text(16,45,("27 mm cube     /     6 faces" if paper_cube else f"20 mm draw tiles     /     {size} outcomes"),3.7)
        if paper_cube:
            cube(page,i,faces[name])
            notes = ["Cut the solid outline. Score dashed lines and fold the printing outward.",
                     "Glue each lettered flap inside the edge with the same letter."]
        else:
            tokens(page,i,faces[name])
            notes = ["Cut each square. Use one opaque bag per named set. Draw one tile blindly.",
                     "Replace the tile and mix after each draw to keep the outcomes independent."]
        for j,note in enumerate(notes):
            page.text(16,155+j*5,note)
        page.line([(16,168),(194,168)],width=.35)
        page.text(16,177,"ROLL TABLE",4.6,bold=True)
        page.text(16,184,"From this die's side. + marks a requested advantage. Counts include all ties.",3.15)
        for x,title in [(16,"OPPONENT"),(78,"WIN"),(100,"TIE"),(122,"LOSS"),(147,"RAW WIN")]:
            page.text(x,194,title,2.8,bold=True,color=BLUE)
        rows = [r for r in audit["matrix"] if r["left"]==name and r["right"]!=name]
        for j,r in enumerate(rows):
            y = 202+j*7
            label = ('+ ' if r['required'] else '')+r['right']
            for x,v in [(16,label),(78,r["wins"]),(100,r["ties"]),(122,r["losses"]),(147,r["raw_win"])]:
                page.text(x,y,v,3.5)
        rule = "Reroll a tie. Advantage means more wins than losses." if spec['rule']=="reroll" else "Ties score zero. Advantage means winning over half of all rolls."
        page.text(16,258,rule)
        page.text(16,264,"Requested advantages: "+("all met." if audit["target_met"] else "one or more missed."),bold=True)
        page.line([(16,278),(66,278)], "scale", .5)
        for x in (16,66):
            page.line([(x,276),(x,280)],"scale-tick")
        page.text(72,279,"50 mm   /   A4   /   Print at actual size (100%).",3.2)
        pages.append(page)
    return pages


def pdf_bytes(pages):
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
            b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>']
    kids = []
    for sheet in pages:
        number = len(objs)+1
        kids.append(f'{number} 0 R')
        objs.append((f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.276 841.890] '
                     f'/Resources << /Font << /FR 3 0 R /FB 4 0 R >> >> /Contents {number+1} 0 R >>').encode())
        commands = sheet.pdf_commands()
        objs.append(f'<< /Length {len(commands)} >>\nstream\n'.encode()+commands+b'endstream')
    objs[1] = f'<< /Type /Pages /Count {len(kids)} /Kids [{" ".join(kids)}] >>'.encode()
    output = bytearray(b'%PDF-1.4\n')
    offsets = [0]
    for n,obj in enumerate(objs,1):
        offsets.append(len(output))
        output.extend(f'{n} 0 obj\n'.encode()+obj+b'\nendobj\n')
    start = len(output)
    output.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for pos in offsets[1:]:
        output.extend(f'{pos:010} 00000 n \n'.encode())
    output.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode())
    return bytes(output)
