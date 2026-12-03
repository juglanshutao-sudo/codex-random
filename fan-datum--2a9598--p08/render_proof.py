"""Render a small contact sheet from a saved A4 template PDF."""
import argparse
import math
import fitz
from PIL import Image, ImageOps


def render(path, dest):
    with fitz.open(path) as pdf:
        cards=[]
        for p in pdf:
            pix=p.get_pixmap(matrix=fitz.Matrix(.8,.8),alpha=False)
            im=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            cards.append(ImageOps.expand(im,border=1,fill="#a5aea6"))
    cols=min(3,len(cards))
    rows=math.ceil(len(cards)/cols)
    w,h=cards[0].size
    canvas=Image.new("RGB",(cols*w+(cols+1)*10,rows*h+(rows+1)*10),"#e1e5dd")
    for i,card in enumerate(cards):
        canvas.paste(card,(10+(i%cols)*(w+10),10+(i//cols)*(h+10)))
    canvas.save(dest)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    parser.add_argument("output_png")
    args=parser.parse_args()
    render(args.pdf,args.output_png)
