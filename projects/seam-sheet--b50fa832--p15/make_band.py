"""Make the three-page rolled-cord band fixture; run from the project directory."""
import argparse
from pathlib import Path

import pymupdf as pdf

from make_example import MM, INK, TEAL, CLAY, box, point


def make_band(path):
    with pdf.open() as master, pdf.open() as tiles:
        p=master.new_page(width=160*MM,height=50*MM)
        # Both cut edges are straight and bleed to the page ends. All six
        # orders explain the repeated strips equally well.
        for y in (7,43):
            p.draw_line(point(0,y),point(160,y),color=INK,width=.9)
        for x,name in ((30,"STUD"),(80,"FOLD"),(130,"SOCKET")):
            if name=="FOLD":
                p.draw_line(point(x,10),point(x,30),color=TEAL,width=.8,dashes="[3 2] 0")
            else:
                p.draw_circle(point(x,24),3*MM,color=CLAY,width=.9)
                p.draw_line(point(x-2,24),point(x+2,24),color=CLAY,width=.6)
                p.draw_line(point(x,22),point(x,26),color=CLAY,width=.6)
            w=pdf.get_text_length(name,fontname="hebo",fontsize=8)
            p.insert_text(point(x,36)-(w/2,0),name,fontname="hebo",fontsize=8,color=TEAL)
        for c in (2,0,1):
            t=tiles.new_page(width=60*MM,height=50*MM)
            t.show_pdf_page(t.rect,master,0,clip=box(c*50,0,c*50+60,50))
        tiles.save(path,deflate=True,no_new_id=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    make_band(parser.parse_args().output)
