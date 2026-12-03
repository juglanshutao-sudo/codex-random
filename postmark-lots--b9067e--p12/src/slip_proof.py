"""Use both halves of the published A4 pencil card on different actual book paths."""
from pathlib import Path
import fitz

from routes import ROOT
from proof import compact, need_text, raster

def only(rects):
    assert len(rects)==1, rects
    return rects[0]

def lookup(p, words, region):
    return only(p.search_for(words,clip=region))

def filled_slips(card_file, reader_file, image_output=None):
    with fitz.open(card_file) as cards, fitz.open(reader_file) as reader:
        assert len(cards)==1
        page=cards[0]
        assert abs(page.rect.width-297*72/25.4)<.02 and abs(page.rect.height-210*72/25.4)<.02
        font=next(f for f in reader[0].get_fonts() if f[4]=='body')
        page.insert_font(fontname='proofink',fontbuffer=reader.extract_font(font[0])[-1])
        repl_color=(.12,.28,.45)
        for example in [
            (0,2,'裁衣埠','12','纽扣','棉衣',7,18,14,'我隔着封摸见那粒扣子','后来只把它压在纸上揉了揉'),
            (1,6,'绞索弄','12','红线','线结',10,22,15,'照你留的走法，我会走到水边','两只手各握着半段'),
        ]:
            side,die,street,gate,obj,stamp,first,reply,third,said,heard=example
            x=page.rect.width/2*side
            half=fitz.Rect(x+10,10,x+page.rect.width/2-10,page.rect.height-10)
            region=fitz.Rect(half.x0,225,half.x1,550)
            assert '巡投信笺' in page.get_textbox(half)
            # Validate independently that all the information to be written on
            # this half-sheet can be copied from the selected printed route.
            y=221+45*(die-1)
            need_text(reader[2],(292,y,382,y+43),street+' '+gate)
            street_label=only(reader[3].search_for(street))
            need_text(reader[3],(231,street_label.y0-4,302,street_label.y1+4),f'{first:02d} 页')
            assert said in reader[first-1].get_text()
            need_text(reader[first-1],(158,412,217,447),stamp)
            assert lookup(reader[22],obj,fitz.Rect(25,215,75,491))
            stamp_pos=only(reader[22].search_for(stamp))
            need_text(reader[22],(stamp_pos.x0-2,stamp_pos.y0-2,stamp_pos.x1+47,stamp_pos.y1+2),stamp+f'{reply:02d}')
            assert heard in reader[reply-1].get_text()
            need_text(reader[reply-1],(86,451,235,482),f'{third:02d} 页')
            assert '签收' in reader[23].get_text()
            fields={'问号':'丙','点数':str(die),'街名':street,'门牌':gate,
                    '物件':obj,'戳字':stamp,'首封页':f'{first:02d}','回信页':f'{reply:02d}',
                    '补读页':f'{third:02d}','签收日':'12 / 03'}
            for lbl,val in fields.items():
                label=lookup(page,lbl,region)
                baseline=label.y1-3
                spot=(label.x0+48,baseline)
                width=fitz.get_text_length(val,fontname='china-s',fontsize=13)
                assert spot[0]+width<half.x1
                page.insert_text(spot,val,fontname='proofink',fontsize=13,color=repl_color)
                written=page.get_textbox(fitz.Rect(spot[0]-.5,baseline-18,spot[0]+100,baseline+5))
                assert compact(val) in compact(written)
            for prompt,line in [('首封里，我读到',said),('回信里，另一人记得',heard)]:
                label=lookup(page,prompt,region)
                baseline=label.y1+23
                box=fitz.Rect(label.x0,baseline-17,half.x1-10,baseline+5)
                before=page.get_pixmap(clip=box,colorspace=fitz.csGRAY)
                assert min(before.samples)>225
                page.insert_text((label.x0,baseline),line,fontname='proofink',fontsize=13,color=repl_color)
                assert line in page.get_textbox(box)
        if image_output:
            raster(page,1.25).save(image_output,optimize=True)
    print('PASS: one A4, two independent writable halves. 丙2 07→18→14→24 and 丙6 10→22→15→24 checked in book and recorded on separate slips, with four corresponding lines.')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cards',type=Path,default=ROOT/'edition/postmark-lots-route-slips.pdf')
    parser.add_argument('--pdf',type=Path,default=ROOT/'edition/postmark-lots.pdf')
    parser.add_argument('--example-image',type=Path)
    args=parser.parse_args()
    filled_slips(args.cards,args.pdf,args.example_image)
