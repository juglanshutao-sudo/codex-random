"""Write original zero-filled test images from explicit geometry values."""
import gzip
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = dict(dim=[4,3,2], pixdim=[1,2,3,4], xyzt_units=2, qform_code=1, sform_code=1,
               quatern_bcd=[0,0,0], qoffset=[0,0,0], srow=[[2,0,0,3],[0,3,0,4],[0,0,4,0]])


def build(case, endian='<'):
    data = bytearray(352)
    def put(offset,fmt,*values):
        struct.pack_into(endian+fmt,data,offset,*values)
    shape = case['dim']
    put(0,'i',348)
    put(40,'8h',len(shape),*shape,*([1]*(7-len(shape))))
    put(70,'2h',2,8)
    pd=case['pixdim']
    put(76,'8f',*pd,*([1.]*(8-len(pd))))
    put(108,'f',352.)
    data[123]=case['xyzt_units']
    put(252,'2h',case['qform_code'],case['sform_code'])
    put(256,'3f',*case['quatern_bcd'])
    put(268,'3f',*case['qoffset'])
    for o,row in zip((280,296,312),case['srow']):
        put(o,'4f',*row)
    data[344:348]=b'n+1\0'
    return bytes(data)+bytes(math.prod(shape))


def main():
    samples=ROOT/'samples'
    (samples/'shift-3-4.nii').write_bytes(build(DEFAULT))
    (samples/'shift-be-microns.nii.gz').write_bytes(gzip.compress(build(
        dict(DEFAULT,pixdim=[1,2000,3000,4000],xyzt_units=3,
             srow=[[2000,0,0,3000],[0,3000,0,4000],[0,0,4000,0]]),'>'),mtime=0))
    shear = dict(DEFAULT,srow=[[2,0.5,0,-1],[0,4,-1,0],[0,0,4,2]])
    (samples/'shear-and-shift.nii').write_bytes(build(shear))
    upstream=json.loads((samples/'example4d-geometry.json').read_text())
    (samples/'example4d-geometry.nii.gz').write_bytes(gzip.compress(build(upstream),mtime=0))


if __name__=='__main__':
    main()
