"""Check the exported artifact, then render real PDF pages to reviewable evidence."""
from pathlib import Path
import fitz
from PIL import Image
from roster import CAST, BILLS
from verify import analyze

if __name__=='__main__':
    root=Path(__file__).parent
    pdf=fitz.open(root/'print/encore-line.pdf')
    assert len(pdf)==5
    tiles=[]
    for i,page in enumerate(pdf):
        assert abs(page.rect.width-595.28)<.1 and abs(page.rect.height-841.89)<.1
        # Text extraction can pass even if CJK glyph IDs in a subset render blank.
        title_ink=page.get_pixmap(clip=(36,75,280,109),colorspace=fitz.csGRAY)
        assert sum(c<160 for c in title_ink.samples)>550, f'Chinese title ink missing on page {i+1}'
        for block in page.get_text('blocks'):
            assert page.rect.contains(fitz.Rect(block[:4])), (i,block)
        pix=page.get_pixmap(matrix=fitz.Matrix(.75,.75))
        tile=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
        tiles.append(tile)
        if i==1:
            for actor in CAST.values():
                assert actor.name in page.get_text()
            tile.save(root/'evidence/deck.webp',quality=90)
    for bid,b in BILLS.items():
        assert b.title in pdf[2].get_text() and b.title in pdf[4].get_text()
        assert ' '.join(b.order) in pdf[2].get_text()
        assert '   '.join(analyze(b)['example']) in pdf[4].get_text()
    w,h=tiles[0].size
    spread=Image.new('RGB',(3*w+40,2*h+30),'#ccd1cf')
    for i,tile in enumerate(tiles):
        spread.paste(tile,(10+(i%3)*(w+10),10+(i//3)*(h+10)))
    spread.thumbnail((900,900))
    spread.save(root/'evidence/print-overview.webp',quality=85)
    print('5 A4 pages; 8 actor names; 8 printed bills, orders and solutions checked; all text blocks inside A4.')
