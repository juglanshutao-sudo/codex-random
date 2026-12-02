"""Original, full-size wall organiser pattern. All coordinates below are millimetres."""
import argparse
from pathlib import Path

import pymupdf as pdf

MM = 72 / 25.4
WIDTH, HEIGHT = 606, 867
INK = (.12, .16, .18)
TEAL = (.02, .36, .37)
CLAY = (.60, .24, .12)


def point(x, y):
    return pdf.Point(x * MM, y * MM)


def box(a, b, c, d):
    return pdf.Rect(point(a, b), point(c, d))


def draw_master():
    doc = pdf.open()
    page = doc.new_page(width=WIDTH * MM, height=HEIGHT * MM)

    def line(x, y, x2, y2, color=INK, width=.35, dash=None):
        page.draw_line(point(x,y), point(x2,y2), color=color, width=width*MM, dashes=dash)

    def label(x, y, content, size=4, color=INK, bold=False):
        page.insert_text(point(x,y), content, fontsize=size*MM, fontname="hebo" if bold else "helv", color=color)

    page.draw_rect(box(13, 12, 593, 852), width=1.2, color=INK)
    page.draw_rect(box(23, 22, 583, 842), width=.8, dashes="[5 4] 0", color=TEAL)
    label(35, 47, "LOOM ROOM   /   WORKSHOP PATTERN  01", 4, TEAL, True)
    label(34, 71, "The studio organiser", 16, INK, True)
    label(35, 85, "Full-size back panel and pocket placement guide", 5)
    label(35, 100, "Cut 2 back panels on the outer solid line. A 10 mm seam allowance is included.", 4)
    label(35, 108, "Transfer the coloured pocket maps to the right side of the front panel.", 4)
    label(35, 116, "Finished panel: 560 x 820 mm. Hang using three 25 mm webbing loops.", 4)
    line(455,69,555,69,CLAY,.6)
    for i in range(11):
        x=455+i*10
        line(x,69,x,65 if i%5 else 61,CLAY)
    label(455,80,"100 mm  /  PRINT AT 100%",4,CLAY,True)
    # The positioning marks correspond to loops captured in the top seam.
    for x in (69,292,516):
        line(x,17,x,27,CLAY,.6)
        line(x+25,17,x+25,27,CLAY,.6)
        label(x-2,35, "LOOP  25", 3, CLAY)
    for title, top, bottom, left, right, dividers, sizes in [
        ("01   SMALL TOOLS", 163, 333, 46, 555, (102, 178, 252, 357, 453), "529 x 200"),
        ("02   THREAD & NOTIONS", 397, 594, 57, 564, (139, 267, 428), "527 x 227"),
        ("03   PAPER & RULERS", 654, 809, 41, 548, (239, 395), "527 x 185"),
    ]:
        label(left,top-9,title,6,TEAL,True)
        page.draw_rect(box(left,top,right,bottom), color=TEAL, width=1.1)
        label(left+6,top+12,"FOLDED TOP EDGE",3.3,TEAL)
        label(left+6,bottom-8, "POCKET BLANK     "+sizes+" mm", 3.6)
        for i,x in enumerate(dividers):
            line(x,top,x,bottom,TEAL,.32,"[7 4] 0")
            line(x-2,top+2,x+2,top+2,CLAY,.65)
            label(x+3,top+21, str(i+1),4,CLAY,True)
    label(38,834,"SEAMSHEET   /   STUDIO SERIES",3.5,TEAL,True)
    label(438,834,"GRAIN   parallel to long edge",3.5)
    return doc


def tile(master, order, destination):
    out = pdf.open()
    for cell in order:
        y,x=divmod(cell,3)
        page=out.new_page(width=210*MM,height=297*MM)
        page.show_pdf_page(page.rect, master, 0, clip=box(x*198,y*285,x*198+210,y*285+297))
    out.save(destination, garbage=4, deflate=True, no_new_id=True)
    out.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    directory=parser.parse_args().directory
    directory.mkdir(parents=True,exist_ok=True)
    with draw_master() as master:
        master.save(directory/"organiser-master.pdf", deflate=True, no_new_id=True)
        order=[5,0,8,3,1,7,4,2,6]
        tile(master,order,directory/"shuffled.pdf")
        tile(master,[c for c in order if c!=4],directory/"missing.pdf")


if __name__=="__main__":
    main()
