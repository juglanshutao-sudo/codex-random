"""Author the original Night Line graphics and optional synthesized companion."""
import argparse
from array import array
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
COLORS = [0x112,0x234,0x456,0x679,0x8ab,0xada,0xffd,0xfc7,
          0xd86,0x966,0x756,0x568,0x789,0x9bc,0xbcd,0xfec]
# Seven hand-entered five-bit rows per capital. All lettering uses these masks.
FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/', [
 '0e11111f111111','1e11111e11111e','0f10101010100f','1e11111111111e',
 '1f10101e10101f','1f10101e101010','0e11101711110e','1111111f111111',
 '0e04040404040e','0702020212120c','11121418141211','1010101010101f',
 '111b1511111111','11191915131311','0e11111111110e','1e11111e101010',
 '0e11111115120d','1e11111e141211','0f10100e01011e','1f040404040404',
 '1111111111110e','11111111110a04','11111115151b11','11110a040a1111',
 '11110a04040404','1f01020408101f','0e11131519110e','040c040404040e',
 '0e11010204081f','1e01010e01011e','02060a121f0202','1f10101e01011e',
 '0e10101e11110e','1f010204080808','0e11110e11110e','0e11110f01010e',
 '01020204080810']))

def lettering(draw, x, y, text, color, scale=1):
    for char in text:
        for dy, value in enumerate(bytes.fromhex(FONT.get(char, '00'*7))):
            for dx in range(5):
                if value & (16 >> dx):
                    a,b = x + dx*scale,y + dy*scale
                    draw.rectangle((a,b,a+scale-1,b+scale-1),fill=color)
        x += 6*scale


LYRICS = [('THE LAST LIGHT', 'RIDES THE RAIL'), ('THE FIRST BIRD', 'KNOWS THE WAY')]


def scene(dawn=False):
    img = Image.new('L',(300,216),0)
    d = ImageDraw.Draw(img)
    lettering(d, 20, 21, 'NIGHT LINE', 6)
    lettering(d, 234, 21, '02 / 02' if dawn else '01 / 02', 4)
    d.line((20,35,279,35), fill=2)
    # Circular moon / rising sun, distant hills, and the silhouette of a viaduct.
    d.ellipse((205,43,246,84),fill=7 if dawn else 15)
    if not dawn:
        d.ellipse((198,39,234,75),fill=0)
    for x,y in [(29,54),(59,43),(93,56),(142,47),(177,61),(261,56),(119,66)]:
        d.point((x,y),fill=4)
        if x in (59,177):
            d.line((x-2,y,x+2,y),fill=3)
            d.line((x,y-2,x,y+2),fill=3)
    d.polygon([(20,84),(49,67),(72,76),(114,52),(143,69),(177,58),
               (204,74),(245,60),(279,78),(279,98),(20,98)],fill=10 if dawn else 1)
    d.polygon([(20,90),(53,80),(76,86),(122,72),(158,89),(205,75),
               (238,86),(258,78),(279,84),(279,99),(20,99)],fill=2)
    d.rectangle((20,88,279,91),fill=3)
    for x in range(24,277,19):
        d.rectangle((x,92,x+2,99),fill=3)
    start = 154 if dawn else 63
    for j in range(3):
        x = start + j*21
        d.polygon([(x,86),(x,81),(x+3,78),(x+16,78),(x+19,81),(x+19,86)],fill=4)
        for w in (3,8,13):
            d.rectangle((x+w,80,x+w+2,82),fill=7)
    for row,line in enumerate(LYRICS[int(dawn)]):
        lettering(d,21,115+row*25,line,6,2)
    d.line((20,168,279,168),fill=2)
    lettering(d,20,179, 'DAWN / EASTBOUND' if dawn else 'DUSK / EASTBOUND',4)
    for k in range(12):
        d.rectangle((235+4*k,180,236+4*k,184),fill=7 if k < (12 if dawn else 5) else 2)
    return img


def mul(a,b):
    product = 0
    while b:
        if b & 1:
            product ^= a
        a <<= 1
        if a & 64:
            a ^= 0x43
        b >>= 1
    return product


def parity(data, degree):
    # Systematic RS over GF(64), roots 1, 2, 4, 8. Descending polynomial order.
    g = [1]
    for bit in range(degree):
        extended = g + [0]
        for j, c in enumerate(g):
            extended[j+1] ^= mul(c, 1 << bit)
        g = extended
    work = list(data) + [0]*degree
    for i in range(len(data)):
        coeff = work[i]
        for j, c in enumerate(g):
            work[i+j] ^= mul(coeff,c)
    return bytes(work[-degree:])


def pack(op, data):
    head = bytes([9,op])
    body = head + parity(head,2) + bytes(data).ljust(16,b'\0')
    return body + parity(body,4)


def tile_packets(img):
    for r in range(18):
        for c in range(50):
            pixels = list(img.crop((6*c,12*r,6*c+6,12*r+12)).tobytes())
            values = sorted(set(pixels))
            if values == [0]:
                continue
            if len(values) <= 2:
                bg,fg = values[0],values[-1]
                planes = [(6,bg,fg,[p==fg for p in pixels])]
            else:
                planes = [(6 if b==0 else 38,0,1 << b,[p & (1 << b) for p in pixels])
                          for b in range(4) if b==0 or any(v & (1 << b) for v in values)]
            for op,bg,fg,bits in planes:
                rows = [sum((32 >> x) for x in range(6) if bits[y*6+x]) for y in range(12)]
                yield pack(op,[bg,fg,r,c,*rows])


def highlight(img, y, lo, hi):
    for r in range(y//12,(y+13)//12+1):
        for c in range(lo//6,hi//6+1):
            bits = []
            for yy in range(r*12,r*12+12):
                bits.append(sum((32 >> dx) for dx in range(6)
                                if y <= yy < y+14 and lo <= c*6+dx <= hi
                                and img.getpixel((c*6+dx,yy)) == 6))
            if any(bits):
                yield pack(38,[0,6^7,r,c,*bits])


def track():
    packets = [bytes(24)] * 4800
    def put(tick, run):
        run = list(run)
        assert tick+len(run) <= len(packets) and not any(any(p) for p in packets[tick:tick+len(run)])
        packets[tick:tick+len(run)] = run
    for part in range(2):
        t = part*2400
        img = scene(bool(part))
        put(t,[pack(1,[0,i]) for i in range(16)])
        for half in range(2):
            put(t+16+half,[pack(30+half,[v for rgb in COLORS[half*8:half*8+8] for v in (rgb>>6,rgb&63)])])
        put(t+18,[pack(2,[1])])
        put(t+19,tile_packets(img))
        beat = t+850
        for row,line in enumerate(LYRICS[part]):
            x=21
            for word in line.split():
                put(beat,highlight(img,115+25*row,x,x+len(word)*12-1))
                beat+=180
                x+=(len(word)+1)*12
    put(2070,[pack(24,[0,2,3])])       # sub-tile left/up motion
    put(2090,[pack(24,[0,32,32])])     # coarse copy left/up
    put(2170,[pack(20,[1,16,0])])      # coarse preset right
    put(4580,[pack(28,[0,0,0,0,0,0,0,20,0,0,0,0,0,0,0,0])])
    return b''.join(packets)


def audio(path):
    rate = 22050
    melody = [62,65,69,67,64,62,60,57,62,67,70,69,65,64,62,60]
    samples = array('h')
    for i in range(16*rate):
        t = i / rate
        note = melody[int(t)]
        u = t % 1
        f = 440 * 2**((note-69)/12)
        env = min(1,u*90)*math.exp(-u*4.3)*min(1,(1-u)*35)
        sound = math.sin(2*math.pi*f*u) + 0.24*math.sin(4*math.pi*f*u)
        samples.append(round(6800*env*sound))
    if sys.byteorder != 'little':
        samples.byteswap()
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','s16le','-ar',str(rate),
                    '-ac','1','-i','pipe:0','-map_metadata','-1','-b:a','48k',str(path)],
                   input=samples.tobytes(),check=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--audio',action='store_true')
    p.add_argument('--out',type=Path,default=HERE)
    opts=p.parse_args()
    opts.out.mkdir(parents=True,exist_ok=True)
    (opts.out/'night-line.cdg').write_bytes(track())
    damaged = [pack(1,[1]),bytes(24),pack(45,[1]),pack(6,[0,1,18,50]),
               pack(20,[3,48,0]),pack(2,[2])]
    (opts.out/'diagnostic.cdg').write_bytes(b''.join(damaged))
    if opts.audio:
        audio(opts.out/'night-line.mp3')
