"""A4 activity sheet and keyed solution. Geometry uses vector strokes throughout."""
from html import escape
from engine import tile_id

INK = "#183632"
PALETTE = ["#9ccbb8","#f1bc93","#a8bdde","#e5d193","#c5afd0","#bcd59b",
           "#e8aaa6","#a4cdd6","#d5c1a1","#c6bfe1","#a6d3af","#dbb4a1"]

def sheet(puzzle, solution=None):
    answer = solution is not None
    chunks = ['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 794 1123">',
              '<title>'+escape(puzzle.title)+(' — solution' if answer else ' — puzzle')+'</title>',
              '<rect width="794" height="1123" fill="#fbfaf4"/>']
    add = chunks.append
    def line(x,y,u,v,color=INK,width=1):
        add(f'<path d="M{x:.3f} {y:.3f} L{u:.3f} {v:.3f}" stroke="{color}" stroke-width="{width}" fill="none"/>')
    def text(x,y,s,size,serif=False,bold=False,color=INK,anchor="start"):
        family = "DejaVu Serif,serif" if serif else "DejaVu Sans,sans-serif"
        weight = "bold" if bold else "normal"
        add(f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-family="{family}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def rect(x,y,w,h,fill):
        add(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}"/>')
    def shape(cells,x0,y0,scale,fill,border,grid=False):
        cells = set(map(tuple, cells))
        for x,y in sorted(cells):
            lx, ty = x0+x*scale, y0+y*scale
            rect(lx, ty, scale, scale, fill)
        for x,y in sorted(cells):
            lx, ty = x0+x*scale, y0+y*scale
            for neigh, edge in [((x,y-1),(lx,ty,lx+scale,ty)),((x+1,y),(lx+scale,ty,lx+scale,ty+scale)),
                                ((x,y+1),(lx,ty+scale,lx+scale,ty+scale)),((x-1,y),(lx,ty,lx,ty+scale))]:
                if neigh not in cells:
                    line(*edge,width=border)
                elif grid and neigh < (x,y):
                    line(*edge,color="#86958c",width=.75)
    line(55,57,739,57,width=2)
    text(55,89,"ORBIT COVER   /   TILE WORKSHOP",13,bold=True)
    text(739,89,"ANSWER KEY" if answer else "PUZZLE SHEET",13,bold=True,anchor="end")
    title_size = min(46, 630 / max(1,len(puzzle.title)))
    text(53,169,puzzle.title,title_size,serif=True)
    text(55,208,"A complete tiling of the printed board." if answer else "Cover the board exactly using every tile in the tray.",17)
    text(55,236,"Quarter-turns and flips allowed." if puzzle.reflect else "Quarter-turns allowed. Keep the printed side up.",15)
    line(55,271,739,271)
    text(55,299,"01    BOARD",13,bold=True)
    text(739,299,f"{len(puzzle.board)} cells",13,anchor="end")
    scale = min(55, 620/puzzle.width, 309/puzzle.height)
    bx,by = (794-puzzle.width*scale)/2, 465-puzzle.height*scale/2
    if answer:
        for item in solution:
            cells = list(map(tuple,item["cells"]))
            shape(cells,bx,by,scale,PALETTE[ord(item["tile"])-65],min(3,scale*.09),True)
            x,y = min(cells,key=lambda p:(p[1],p[0]))
            text(bx+(x+.5)*scale,by+(y+.66)*scale,item["tile"],round(scale*.43,1),bold=True,anchor="middle")
    else:
        shape(puzzle.board,bx,by,scale,"#fffef9",2.6,True)
    line(55,656,739,656)
    text(55,688,"02    TILE TRAY",13,bold=True)
    text(739,688,f"{sum(k.count for k in puzzle.kinds)} pieces",13,anchor="end")
    count=len(puzzle.kinds)
    cols=min(4,count)
    width=684/cols
    for i,kind in enumerate(puzzle.kinds):
        x,y=55+(i%cols)*width,713+(i//cols)*99
        form=kind.forms[0]
        fw,fh=max(a for a,_ in form)+1,max(b for _,b in form)+1
        ss=min(18,(width-66)/fw,61/fh)
        rect(x+1,y,width-3,89,"#eef0e7")
        text(x+13,y+22,tile_id(i),15,bold=True)
        text(x+13,y+63,f"×{kind.count}",13)
        shape(form,x+52+(width-66-fw*ss)/2,y+(89-fh*ss)/2,ss,PALETTE[i],1.25,True)
    line(55,1043,739,1043,width=1.5)
    text(55,1071,"ORBIT COVER",12,bold=True)
    text(739,1071,"Answer  /  fixed board" if answer else "Draw tile boundaries in pencil.",13,anchor="end")
    add('</svg>')
    return '\n'.join(chunks)+'\n'
