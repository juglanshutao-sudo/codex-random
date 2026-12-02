"""Verify the issued PDFs, including their printable content. PyMuPDF + Pillow."""
from pathlib import Path
import argparse
import re
import fitz
from PIL import Image, ImageOps
from duet import BASE, DEFAULT, initial, load_case


def verify(case,folder,preview=None):
    expected = ['00-rules','01-west','02-east','03-log','04-sealed','05-walkthrough']
    images = []
    for i,name in enumerate(expected):
        path = folder/(name+'.pdf')
        with fitz.open(path) as doc:
            assert len(doc) == 1, path
            page = doc[0]
            assert 594 < page.rect.width < 596 and 841 < page.rect.height < 843
            text = page.get_text()
            compact = ''.join(text.split())
            assert case['title'] in compact, path
            assert len(page.get_fonts()) > 0
            for block in page.get_text('blocks'):
                assert 24 < block[0] < block[2] < page.rect.width-24
                assert 24 < block[1] < block[3] < page.rect.height-24
            if i in (1,2):
                own = i-1
                for clue in case['roles'][own]['clues']:
                    assert clue['text'] in compact
                for clue in case['roles'][1-own]['clues']:
                    assert clue['text'] not in compact
                words = [line.replace(' ','') for line in text.splitlines()
                         if re.fullmatch(r'[A-E](?: *[A-E]){4}',line)]
                assert sorted(words)==list(initial(case)[own]),words
            if i == 3:
                for k in range(case['budget']):
                    assert f'{k+1:02}' in text
            pix = page.get_pixmap(matrix=fitz.Matrix(.6,.6))
            img = Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
            images.append(ImageOps.expand(img,border=2,fill='#555555'))
            print(f'{path.name}: 1 A4 page, shown text within 24 pt margins; {img.size} pixels')
    if preview:
        w,height = images[0].size
        grid = Image.new('RGB',(w*3,height*2),'white')
        for i,img in enumerate(images):
            grid.paste(img,(i%3*w,i//3*height))
        grid.save(preview,optimize=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',type=Path,default=DEFAULT)
    p.add_argument('--dir',type=Path)
    p.add_argument('--preview',type=Path)
    args=p.parse_args()
    c=load_case(args.case)
    verify(c,args.dir or BASE/'print'/c['id'],args.preview)
