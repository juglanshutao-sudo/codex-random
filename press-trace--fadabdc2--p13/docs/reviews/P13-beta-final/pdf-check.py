from pathlib import Path
import pymupdf,sys,json
from PIL import Image,ImageDraw
root=Path(sys.argv[1])
evidence=Path(sys.argv[2]); thumbnails=[]
for folder in ['p13-final-ada','p13-final-long']:
    path=root/folder/'booklet.pdf'
    with pymupdf.open(path) as doc:
        print(folder,len(doc),[round(v,2) for v in [doc[0].rect.width,doc[0].rect.height]])
        def render(page,scale):
            v=page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
            return Image.frombytes('RGB',(v.width,v.height),v.samples)
        for i,page in enumerate(doc):
            text=page.get_text()
            assert f'{i+1} / {len(doc)}' in ' '.join(text.split())
            thumbs=render(page,.45)
            thumbnails.append(thumbs)
        if folder.endswith('ada'):
            assert 'Waymark · Traded sides' in doc[2].get_text()
            render(doc[2],1.05).save(evidence/'ada-card.png')
        else:
            assert 'Hold' in doc[7].get_text()
            render(doc[4],1.05).save(evidence/'lee-page-5.png')
im=Image.new('RGB',(380*2,270*7),'white')
for i,p in enumerate(thumbnails): im.paste(p,(i%2*380,i//2*270))
im.save(evidence/'reopened-packets.png')
