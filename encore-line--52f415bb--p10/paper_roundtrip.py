"""Digitally fill the real print sheet, read its seven moves back, replay them."""
from pathlib import Path
import fitz
from PIL import Image
from game import evaluate, read_log
from roster import BILLS, VOICE

ROOT=Path(__file__).parent
if __name__=='__main__':
    bid,moves=read_log(ROOT/'examples/midnight.json')
    bill=BILLS[bid]
    expected=evaluate(bill.order,bill.solo,bill.duet,moves)
    with fitz.open(ROOT/'print/encore-line.pdf') as printed:
        sheet=fitz.open()
        sheet.insert_pdf(printed, from_page=3, to_page=3)
    page=sheet[0]
    def fill(x,y,s):
        page.insert_text((x,y),s,fontname='Fzh',fontsize=13,color=(.12,.26,.45))
    def mark(left,top):
        page.draw_polyline([(left+1,top+6),(left+5,top+10),(left+13,top+1)],color=(.12,.26,.45),width=1.7)
    for x,y,s in [(80,171,bid),(285,171,'1'),(110,212,bill.order),(398,212,bill.solo),(490,212,bill.duet)]:
        fill(x,y,s)
    for i,event in enumerate(expected['events']):
        y=341+i*43+26
        for x,s in [(88,event['pair']),(163,event['winner']),(230,VOICE[event['next_voice']]),(320,event['board'])]:
            fill(x,y,s)
        if event['pair']==bill.duet:
            mark(505,341+i*43+15)
    fill(114,711,bill.solo)
    mark(183,700)
    mark(447,700)
    # Reopen bytes to verify the exported marks using geometric extraction.
    with fitz.open(stream=sheet.tobytes(),filetype='pdf') as reopened:
        page=reopened[0]
        recovered=[page.get_textbox(fitz.Rect(80,344+i*43,148,379+i*43)).strip() for i in range(7)]
        assert recovered==moves
        for i,pair in enumerate(recovered):
            top=341+i*43+15
            mark_ink=page.get_pixmap(clip=(507,top+2,515,top+11),colorspace=fitz.csGRAY)
            assert any(value<160 for value in mark_ink.samples)==(pair==bill.duet)
        final=evaluate(bill.order,bill.solo,bill.duet,recovered)
        assert final['result']=='win' and final['duet_met']
        pix=page.get_pixmap(matrix=fitz.Matrix(.95,.95))
        Image.frombytes('RGB',(pix.width,pix.height),pix.samples).save(ROOT/'evidence/filled-replay.webp',quality=90)
    print('Sheet 4: wrote 7 turn pairs, winners, encore voices, remaining lineups; reopened the PDF buffer.')
    print('Recovered moves:',*recovered,'| final:',bill.solo,'| duet:',bill.duet,'| outcome:',final['result'])
