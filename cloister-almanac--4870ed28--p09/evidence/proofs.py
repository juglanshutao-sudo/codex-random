"""Rebuild the process sheet and proofs from the delivered PDF files."""
from pathlib import Path
import math
import sys
import fitz
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from printwork import PAPER,INK,RUST,TIDE,WASH,box,dot,glyph,lines,txt,engraving


def proofs():
    out=ROOT/'evidence'
    doc=fitz.open()
    p=doc.new_page(width=820,height=600)
    box(p,0,0,820,600,PAPER)
    txt(p,23,37,"PLATE TRIALS    /    THE FERRY KEEPER",18,"cobo")
    for x,y,label in [(22,60,"A   DATE WHEEL"),(422,60,"B   TALLY LADDER"),
                      (22,324,"C   FOLDED BANKS"),(422,324,"D   THE FIXED GAUGE")]:
        box(p,x,y,375,232,WASH)
        txt(p,x+12,y+23,label,13,"cobo")
    for i in range(31):
        a=-math.pi/2 + math.tau*i/31
        glyph(p,210+132*math.cos(a),188+80*math.sin(a),201+i,1.8,RUST if i==4 else INK)
    txt(p,164,199,"II   /   29",17,"tiit")
    for c in range(4):
        x=450+c*87
        lines(p,[[(x,112),(x,269)]],TIDE,1)
        for j in range(8 if c<3 else 5):
            y=122+j*19
            glyph(p,x+23,y,201+8*c+j,1.65)
            lines(p,[[(x,y),(x+8,y)]],TIDE,.6)
    for row in range(5):
        for j in range(6):
            x=45+57*j
            y=391+32*row+(j%2)*9
            glyph(p,x,y,201+row*6+j,2.2)
            if j<5:
                lines(p,[[(x+9,y),(x+46,y+(1 if j%2==0 else -1)*9)]],TIDE,.7)
    engraving(p,(435,364,349,79),2,3)
    for j in range(29):
        glyph(p,454+(j+1)%7*50,457+(j+1)//7*19,201+j,1.65,RUST if j==4 else INK)
    p.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(out/'design-studies.png')
    doc.close()
    with fitz.open(ROOT/'edition/field-key.pdf') as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(out/'field-key.png')
    with fitz.open(ROOT/'edition/wall.pdf') as doc:
        doc[0].get_pixmap(matrix=fitz.Matrix(.7,.7)).save(out/'wall-proof.png')
    with fitz.open(ROOT/'edition/book.pdf') as book,fitz.open() as comp:
        page=comp.new_page(width=792,height=600)
        box(page,0,0,792,600,PAPER)
        for m in range(1,13):
            c,r=(m-1)%3,(m-1)//3
            x=12+260*c
            y=14+146*r
            page.show_pdf_page(fitz.Rect(x,y,x+249,y+92),book,m+1,clip=fitz.Rect(35,141,560,333))
            txt(page,x,y+114,f'{m:02}',11,'cobo',RUST)
            from journal import LEAVES
            txt(page,x+26,y+114,LEAVES[m-1][0],14,'tiit')
        page.get_pixmap().save(out/'twelve-plates.png')
        book[1].get_pixmap(matrix=fitz.Matrix(1,1)).save(out/'key-proof.png')
        # Feb 4 and 5 on the 2028 Monday-first reference plate, at 357 px/page.
        book[3].get_pixmap(matrix=fitz.Matrix(.6,.6),clip=fitz.Rect(360,440,502,495),
                           colorspace=fitz.csGRAY).save(out/'reduction-after.png')

if __name__=='__main__':
    proofs()
