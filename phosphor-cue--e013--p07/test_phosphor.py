import unittest
from pathlib import Path
import struct
import zlib

from phosphor import Graphics, seconds

def pkt(op,*data):
    return (bytes([9,op,0,0])+bytes(data)).ljust(24,b'\0')


class RasterTests(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(seconds('01:00.001')*1000,60001)
        self.assertEqual(seconds('1/300')*300,1)
        for val in ('00:60','nan','-1','1/0'):
            with self.assertRaises(ValueError):
                seconds(val)

    def test_palette_mask_and_xor(self):
        g = Graphics()
        g.apply(bytes(x | 192 for x in pkt(31,0x2b,0x34)))
        self.assertEqual(g.colors[8], (170,255,68))
        g.apply(pkt(1,3))
        g.apply(pkt(6,2,8,3,4,*([32]*12)))
        p = 36*300+24
        self.assertEqual(g.vram[p:p+6], bytes([8,2,2,2,2,2]))
        g.apply(pkt(38,1,3,3,4,*([32]*12)))
        self.assertEqual(g.vram[p:p+6], bytes([11,3,3,3,3,3]))

    def test_all_scroll_directions_and_diagonal_wrap(self):
        for op in (20,24):
            for h,dx in enumerate((0,6,-6)):
                for v,dy in enumerate((0,12,-12)):
                    with self.subTest(op=op,h=h,v=v):
                        g=Graphics()
                        orig=bytes((x//6+3*(y//12))%16 for y in range(216) for x in range(300))
                        g.vram[:] = orig
                        g.apply(pkt(op,9,h*16+5,v*16+11))
                        for x,y in [(0,0),(299,215),(0,215),(299,0),(12,25),(294,204),(5,11)]:
                            sx,sy=x-dx,y-dy
                            valid=0<=sx<300 and 0<=sy<216
                            expected=orig[sy%216*300+sx%300] if op==24 or valid else 9
                            self.assertEqual(g.vram[y*300+x],expected)
                        self.assertEqual(g.image('display')[2][0],g.vram[23*300+11])
                        self.assertEqual(g.image('display')[2][-1],g.vram[214*300+298])

    def test_border_is_separate_and_reset_rehomes_view(self):
        g=Graphics()
        g.apply(pkt(1,4))
        g.apply(pkt(2,11))
        g.apply(pkt(24,0,2,3))
        self.assertEqual(g.image('tv')[2][0],11)
        self.assertEqual(g.image('memory')[2][0],4)
        self.assertEqual(g.image('tv')[2][12*300+6],4)
        g.apply(pkt(1,3,1))
        self.assertEqual(g.offset,(2,3))
        g.apply(pkt(1,3,0))
        self.assertEqual(g.offset,(0,0))
        self.assertEqual(g.image('tv')[2][0],11)

    def test_tables_and_legacy_index(self):
        g=Graphics()
        g.apply(pkt(28,0,63,32))
        self.assertEqual(g.alpha[:3],[255,0,125])
        g=Graphics('index')
        g.apply(pkt(28,7))
        self.assertEqual(g.alpha[7],0)
        g.apply(pkt(28,6))
        self.assertEqual(g.alpha[7],255)

    def test_invalid_operands_leave_state_and_channels(self):
        g=Graphics()
        for op,data in ((45,()),(24,(5,0x30,0)),(20,(5,6,0)),(6,(0,1,18,5))):
            self.assertEqual(g.apply(pkt(op,*data))[1],'warning')
        self.assertFalse(any(g.vram))
        self.assertEqual(g.offset,(0,0))
        self.assertEqual(g.apply(pkt(6,16,0,1,1))[1],'filtered')
        self.assertEqual(g.apply(pkt(6,0,16,1,1))[1],'ok')

    def test_png_crc_and_indices(self):
        g=Graphics()
        g.apply(pkt(1,5))
        out=g.png('display')
        pos=8
        while pos < len(out):
            size=struct.unpack('>I',out[pos:pos+4])[0]
            kind=out[pos+4:pos+8]
            body=out[pos+8:pos+8+size]
            self.assertEqual(zlib.crc32(kind+body),int.from_bytes(out[pos+8+size:pos+12+size],'big'))
            if kind==b'IDAT':
                self.assertEqual(zlib.decompress(body),(bytes([0])+bytes([5])*288)*192)
            pos+=12+size

    def test_sample_rs_syndromes(self):
        # Independent logarithm-table evaluation of all six parity equations.
        α=[1]
        for _ in range(62):
            val=α[-1]<<1
            α.append(val^0x43 if val&64 else val)
        log={val:i for i,val in enumerate(α)}
        track=(Path(__file__).parent/'examples/night-line.cdg').read_bytes()
        self.assertEqual(len(track),4800*24)
        for i in range(0,len(track),24):
            data=track[i:i+24]
            if not any(data):
                continue
            for sequence,count in ((data[:4],2),(data,4)):
                for root in range(count):
                    syndrome=0
                    for j,v in enumerate(reversed(sequence)):
                        if v:
                            syndrome ^= α[(log[v]+j*root)%63]
                    self.assertEqual(syndrome,0)

if __name__=='__main__':
    unittest.main()
