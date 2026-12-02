"""Make an original test detector observation with a blank primary HDU."""
import argparse
import struct
from pathlib import Path
from relay import BLOCK, header

def sample(bitpix=16, extra=None, cd=False):
    primary=header(dict(SIMPLE='T',BITPIX='8',NAXIS='0',EXTEND='T'))
    ext=dict(XTENSION="'IMAGE   '",BITPIX=str(bitpix),NAXIS='2',NAXIS1='6',NAXIS2='4',PCOUNT='0',GCOUNT='1',EXTNAME="'DETECTOR'",OBJECT="'Lab lamp'",CTYPE1="'LINEAR'",CTYPE2="'LINEAR'",CUNIT1="'mm'",CUNIT2="'mm'",CRPIX1='2.5',CRPIX2='1.5',CRVAL1='12.5',CRVAL2='-3')
    if cd:
        ext.update(CD1_1='0.5',CD1_2='-0.125',CD2_1='0.125',CD2_2='0.25')
    else:
        ext.update(CDELT1='0.5',CDELT2='0.25',PC1_2='-0.25',PC2_1='0.5')
    ext.update(extra or {})
    code={8:'B',16:'h',32:'i',64:'q',-32:'f',-64:'d'}[bitpix]
    raw=struct.pack('>24'+code,*[10*y+x for y in range(1,5) for x in range(1,7)])
    return primary+header(ext)+raw+b'\0'*(-len(raw)%BLOCK)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    with p.parse_args().output.open('xb') as f:
        f.write(sample())
