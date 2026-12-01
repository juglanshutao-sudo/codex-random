"""Original 9-pin platen proof. Emit raw ESC/P, with no runtime dependencies."""
from pathlib import Path
import math
import sys

# Hand-lettered 3-by-5 display alphabet for this printed instrument card.
GLYPHS = {
    'A':'25275','B':'65656','C':'34443','D':'65556','E':'74647',
    'F':'74644','G':'34553','H':'55755','I':'72227','J':'11152',
    'K':'55655','L':'44447','M':'57755','N':'57775','O':'25552',
    'P':'65644','R':'65655','S':'34216','T':'72222','U':'55557',
    'V':'55552','W':'55575','Y':'55222','0':'75557','1':'26227',
    '2':'61247','3':'61216','4':'55711','5':'74616','6':'34652',
    '7':'71122','8':'25252','9':'25716','/':'11244','-':'00700',
    '.':'00002',' ':'00000'
}
W,H=228,192
dots=set()


def line_text(x,y,text,size=1):
    for i,letter in enumerate(text):
        for row,value in enumerate(GLYPHS[letter]):
            for col in range(3):
                if int(value) & (4 >> col):
                    for dy in range(size):
                        for dx in range(size):
                            dots.add((x+(i*4+col)*size+dx,y+row*size+dy))


def hline(x0,x1,y,step=1):
    dots.update((x,y) for x in range(x0,x1+1,step))


def block(columns):
    return b'\x1b*\x00'+len(columns).to_bytes(2,'little')+bytes(columns)


def build():
    dots.clear()
    line_text(6,3,'COASTAL SURVEY / STATION 07')
    hline(6,221,12)
    line_text(5,18,'TIDE TABLE',4)
    line_text(6,47,'FIELD REGISTER   /   DEC 01')
    hline(6,221,58)
    line_text(6,64,'HT / M')
    for y in (77,94,111,128):
        hline(20,221,y,4)
    for x in (20,70,120,170,220):
        dots.update((x,y) for y in range(75,131,3))
    for y,t in [(76,'3'),(93,'2'),(110,'1'),(127,'0')]:
        line_text(7,y,t)
    previous=None
    crest=128
    for x in range(20,221):
        y=round(103-17*math.sin((x-28)/16)-5*math.sin((x-54)/31))
        dots.update((x,v) for v in range(min(previous or y,y),max(previous or y,y)+2))
        previous=y
        crest=min(crest,y)
    for x,t in [(18,'00'),(68,'06'),(118,'12'),(168,'18'),(214,'24')]:
        line_text(x,134,t)
    hline(6,221,149)
    line_text(6,157,f'PEAK  /  {(128-crest)/17:04.1f} M',2)
    line_text(6,175,'SYNTHETIC TIDE  /  PRINTER PROOF')
    hline(6,221,185,2)
    result=bytearray(b'\x1b@\x1b3\x18')
    for top in range(0,H,8):
        columns=[sum(128>>i for i in range(8) if (x,top+i) in dots) for x in range(W)]
        result.extend(block(columns))
        if 16 <= top <= 32:  # A second ribbon impression only on the title bands.
            result.extend(b'\r'+block(columns))
        result.extend(b'\n')
    return bytes(result+b'\x0c')


if __name__=='__main__':
    Path(sys.argv[1]).write_bytes(build())
