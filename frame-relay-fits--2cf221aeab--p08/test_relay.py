import io
import struct
import tempfile
import unittest
from pathlib import Path
from relay import BLOCK, cut, frame, scan
from sample import sample

class Crops(unittest.TestCase):
    def test_lossless_all_depths_and_calibrations(self):
        for bitpix,fmt in [(8,'B'),(16,'h'),(32,'i'),(64,'q'),(-32,'f'),(-64,'d')]:
            for cd in (False, True):
                src=io.BytesIO(sample(bitpix,cd=cd))
                units=scan(src)
                for x,z,y,w in [(2,4,1,4),(4,2,1,4),(2,4,4,1),(4,2,4,1),(1,1,3,3),(1,6,1,4)]:
                    with tempfile.TemporaryDirectory() as tmp:
                        target=Path(tmp)/'out.fits'
                        cut(src,units,1,f'{x}:{z},{y}:{w}',target)
                        sx,sy=(1 if z>=x else -1),(1 if w>=y else -1)
                        data=target.read_bytes()
                        coords=[(i,j) for j in range(y,w+sy,sy) for i in range(x,z+sx,sx)]
                        expected=[10*j+i for i,j in coords]
                        self.assertEqual(struct.unpack_from('>'+str(len(expected))+fmt,data,BLOCK),tuple(expected))
                        u,=scan(io.BytesIO(data))
                        basis=frame(u.header)
                        for i,j in coords:
                            position=(1+(i-x)*sx,1+(j-y)*sy)
                            world=(12.5+.5*(i-2.5)-.125*(j-1.5),-3+.125*(i-2.5)+.25*(j-1.5))
                            self.assertEqual(basis.world(position),world)
                            self.assertEqual(basis.pixel(world),position)

    def test_failures_leave_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'out.fits'
            for extra in [{'CTYPE1':"'RA---TAN'"},{'PC1_1':'-0.125','PC1_2':'-0.25'},{'CRPIX1A':'0'},{'A_ORDER':'2'},{'CROTA2':'3'},{'CD1_1':'1'}]:
                src=io.BytesIO(sample(extra=extra))
                with self.assertRaises(ValueError):
                    cut(src,scan(src),1,'1:2,2:3',path)
                self.assertFalse(path.exists())
            src=io.BytesIO(sample())
            units=scan(src)
            for i,s in [(0,'1:1,1:1'),(-1,'1:1,1:1'),(1,'4:25,1:1'),(1,'1,2')]:
                with self.assertRaises(ValueError):
                    cut(src,units,i,s,path)
            path.write_bytes(b'keep')
            with self.assertRaises(ValueError):
                cut(src,units,1,'1:3,1:3',path)
            self.assertEqual(path.read_bytes(),b'keep')
        with self.assertRaises(ValueError):
            scan(io.BytesIO(sample()[:-1]))

class CalibrationCards(unittest.TestCase):
    def test_exponent_cards_and_unencodable_product(self):
        from fractions import Fraction
        from relay import number
        cases = [
            ({'CDELT1': '1E-80'}, 'CD1_1', Fraction(1, 10**80)),
            ({'CRVAL1': '1E+80'}, 'CRVAL1', Fraction(10**80)),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for extra, key, expected in cases:
                src = io.BytesIO(sample(extra=extra))
                target = Path(tmp)/key
                cut(src, scan(src), 1, '2:4,2:4', target)
                raw = target.read_bytes()
                self.assertEqual(number(scan(io.BytesIO(raw))[0].header, key), expected)
                self.assertEqual(struct.unpack_from('>9h',raw,BLOCK),
                                 (22,23,24,32,33,34,42,43,44))
            # The exact product has 100 significant digits, more than a card can hold.
            coeff = '9'*50
            src = io.BytesIO(sample(extra={'CDELT1': coeff, 'PC1_1': coeff}))
            target = Path(tmp)/'too-long'
            with self.assertRaisesRegex(ValueError, 'Cannot encode CD1_1 exactly'):
                cut(src, scan(src), 1, '2:4,2:4', target)
            self.assertFalse(target.exists())
