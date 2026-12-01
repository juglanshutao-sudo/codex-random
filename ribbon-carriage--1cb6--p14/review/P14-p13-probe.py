"""Run with PYTHONPATH pointing to the P14 project being reviewed."""
import math
from io import BytesIO
from xml.etree import ElementTree
from PIL import Image
from ribbon import Paper, decode
from print_job import png_page, svg_page

def stripe(mode, data):
    return b'\x1b*' + bytes([mode]) + len(data).to_bytes(2, 'little') + data

for mode, pitch in {0:36,1:18,4:27,5:30,6:24,7:15}.items():
    job=decode(stripe(mode, bytes([0xc0, 1, 0x20])),Paper(1,1))
    expected={(0,0):1,(0,30):1,(pitch,210):1,(pitch*2,60):1}
    assert job.marks[1] == expected
    for i in range(3):
        info=job.inspect(5+i)
        assert sorted(map(tuple,info['hits'])) == sorted(x for x in expected if x[0] == pitch*i)
print('six pitch modes match independent integer tick/pin oracle')

data=stripe(0,b'\x80')+b'\r'+stripe(1,b'\x80')+b'\x0c'+stripe(7,b'\x40')
job=decode(data, Paper(1,1))
assert job.page_count==2 and job.marks[1]=={(0,0):2} and job.marks[2]=={(0,30):1}
for page in [1,2]:
    image=Image.open(BytesIO(png_page(job.marks[page],job.paper)))
    el=ElementTree.fromstring(svg_page(job.marks[page],job.paper))
    circle=next(e for e in el if e.tag.endswith('circle'))
    x, y=int(circle.attrib['cx']),int(circle.attrib['cy'])
    ink=int(circle.attrib['fill'][1:3],16)
    assert ink == (37 if page==1 else 97)
    assert image.size==(270,270)
    assert image.getpixel((27+x//10,27+y//10))==ink
    assert image.getpixel((0,0))==255
print('two sheets, SVG and grayscale PNG centre probes agree with deposited marks')

packet=stripe(0,b'\x80\x01')
for cut in range(1,len(packet)):
    prefix=stripe(0,b'\x80')
    job=decode(prefix+packet[:cut])
    assert job.error['offset']==len(prefix)+cut
    assert job.marks[1]=={(0,0):1}
print('all six truncations preserve prefix and locate EOF')
job=decode(stripe(0,b'\x80'*64),Paper(1,1))
print('last clipped offset',job.inspect(68),'terminal carriage',job.position())
