import sys,re
from pathlib import Path
import pymupdf as pdf
Q=25.4/72
folder=Path(sys.argv[1])
doc=pdf.open(folder/'templates.pdf')
plates={}
for page in doc:
    for drawing in page.get_drawings():
        rect=drawing['rect']
        if len(drawing['items'])<80:
            continue
        words=[w[4] for w in page.get_text('words') if re.fullmatch(r'[AB]\d{2}',w[4]) and rect.contains(pdf.Rect(w[:4]))]
        assert len(words)==1, words
        root={}
        for code, a, b, *_ in drawing['items']:
            width=abs(b.x-a.x)*Q
            if code=='l' and abs(a.y-b.y)<.001 and abs(width-.54)<.002:
                at=(a.x+b.x-rect.x0-rect.x1)*Q/2
                ix=round(at/12)
                assert abs(at-12*ix)<.005
                root[12*ix]=(rect.y1-a.y)*Q
        ident=words[0]
        assert len(root)==(9 if ident.startswith('A') else 5), (ident,root)
        plates[ident]=root
print('A4 page sizes:',[(round(p.rect.width*Q,3),round(p.rect.height*Q,3)) for p in doc])
for b in range(1,10):
    bname=f'B{b:02}'
    good=[]
    flip=[]
    for a in range(1,6):
        aname=f'A{a:02}'
        y=12*(a-3)
        x=12*(b-5)
        z_a=plates[aname][x]
        good.append((z_a-plates[bname][y],aname))
        flip.append((z_a-plates[bname][-y],aname))
    print(bname,'correct worst overlap = %.3f (%s); reversed = %.3f (%s)'%(*max(good),*max(flip)))
print('A02 @ 0', plates['A02'][0], 'B05 @ -12', plates['B05'][-12], 'B05 @ +12', plates['B05'][12])
