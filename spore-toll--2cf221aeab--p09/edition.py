"""Typeset monochrome field sheets in PDF points (A4)."""
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas


def label(c,x,y,value,size=10,font='Helvetica'):
    c.setFont(font,size)
    c.drawString(x,y,str(value))


def print_edition(boards,path):
    c=Canvas(str(path),pagesize=A4,invariant=1)
    c.setTitle("Spore Toll | playable field sheets")
    for page,b in enumerate(boards,1):
        label(c,44,795,"SPORE TOLL     /     SOLITAIRE FIELD SHEETS",11,'Courier-Bold')
        c.line(44,783,550,783)
        label(c,42,737,b.data['title'],34,'Times-Bold')
        label(c,44,710,"Circle your growth. Cross out the rival. Reach every FRUIT before it does.",11)
        label(c,44,685,f"STARTING ENZYME   {b.start.enzyme}                 FRUIT BODIES   {b.cells.count('F')}",11,'Courier-Bold')

        size=min(70,280/(len(b.cells)//b.width))
        left=(595-size*b.width)/2
        top=643
        ranks={i:j+1 for j,i in enumerate(b.order)}
        for i,cell in enumerate(b.cells):
            x=left+(i%b.width)*size
            y=top-(1+i//b.width)*size
            if i < b.width:
                label(c,x+size*.44,top+7,chr(65+i),11,'Courier')
            if i % b.width==0:
                label(c,left-17,y+size*.44,1+i//b.width,11,'Courier')
            if cell=='#':
                c.setFillGray(.83)
                c.rect(x,y,size,size,fill=1)
                c.setFillGray(0)
            else:
                c.rect(x,y,size,size)
            if i in ranks:
                label(c,x+5,y+size-14,str(ranks[i]),9,'Courier')
            symbol={'.':'', '~':'PEAT', '+':'FEED','F':'FRUIT',
                    'R':'RIVAL','P':'YOU','#':'ROCK'}[cell]
            c.setFont('Helvetica-Bold',min(11,size*.17))
            c.drawCentredString(x+size/2,y+size*.43,symbol)

        label(c,44,330,"A turn",18,'Times-Bold')
        rules=[
          "1   Circle one free square sharing a side with ANY of your colony. Rock is impassable.",
          "2   Pay 1 enzyme (PEAT costs 2). You must afford it first. On FEED gain 3 after paying.",
          "3   If you have every FRUIT, win immediately. Otherwise grow the rival once.",
          "4   Cross out the lowest numbered free square sharing a side with ANY rival square.",
          "     The rival ignores enzyme and terrain cost. With no free neighbor it passes.",
          "5   Lose if the rival takes any FRUIT or if you have no legal move. Never reclaim a cell.",
        ]
        for j,s in enumerate(rules):
            label(c,44,307-j*15,s,10)
        label(c,44,197,"Turn ledger",17,'Times-Bold')
        for j in range(3):
            y=165-31*j
            label(c,44,y,['Your move','Rival reply','Enzyme left'][j],10)
            for k in range(12):
                c.rect(126+k*34,y-7,34,26)
                if j==0:
                    label(c,129+k*34,y+10,k+1,6,'Courier')
        c.line(44,67,550,67)
        label(c,44,48,"Small numbers give rival priority. Blank squares cost 1.",10)
        label(c,507,48,f"{page:02d}/{len(boards):02d}",10,'Courier')
        c.showPage()
    c.save()
