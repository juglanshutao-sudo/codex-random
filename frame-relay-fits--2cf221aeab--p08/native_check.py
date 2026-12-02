"""Interoperability exercise using the system CFITSIO shared library, via ctypes."""
import argparse
import ctypes as C
import ctypes.util
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

F = C.c_void_p
I, L, LL, D, S = C.c_int, C.c_long, C.c_longlong, C.c_double, C.c_char_p
P = C.POINTER
REAL_SHA = "ea06ee30b28f1ea2e8ca62c5289756763b7f41356d7fa3291dbc346e2ed34e94"

class Reader:
    def __init__(self):
        name = ctypes.util.find_library('cfitsio')
        if not name:
            raise RuntimeError('Requires CFITSIO shared library')
        self.api = C.CDLL(name)
        signatures = {
            'ffopen': [P(F), S, I], 'ffinit': [P(F), S], 'ffclos': [F],
            'ffcrim': [F, I, I, P(L)], 'ffukys': [F, S, S, S],
            'ffukyd': [F, S, D, I, S], 'ffppr': [F, I, LL, LL, F],
            'ffgpv': [F, I, LL, LL, F, F, P(I)], 'ffmahd': [F,I,P(I)],
            'ffgipr': [F,I,P(I),P(I),P(L)], 'ffgkyd': [F,S,P(D),S],
        }
        for symbol, args in signatures.items():
            getattr(self.api,symbol).argtypes = args + [P(I)]

    def call(self, name, *args):
        status = I()
        getattr(self.api,name)(*args,C.byref(status))
        if status.value:
            raise RuntimeError(f'CFITSIO {name} status {status.value}')

    @contextmanager
    def file(self, path, create=False):
        file = F()
        if create:
            self.call('ffinit',C.byref(file),os.fsencode(path))
        else:
            self.call('ffopen',C.byref(file),os.fsencode(path),0)
        try:
            yield file
        finally:
            self.call('ffclos',file)

    def pixels(self,file):
        bitpix, axes, shape = I(), I(), (L*2)()
        self.call('ffgipr',file,2,C.byref(bitpix),C.byref(axes),shape)
        if axes.value != 2:
            raise ValueError('Expected a two-axis image')
        values = (D*(shape[0]*shape[1]))()
        null = I()
        self.call('ffgpv',file,82,1,len(values),None,values,C.byref(null))
        return list(shape), list(values)

    def numeric(self,file,key):
        value = D()
        self.call('ffgkyd',file,key.encode(),C.byref(value),None)
        return value.value

    def detector(self,path,shape,pixels,scale,origin):
        with self.file(path,create=True) as file:
            self.call('ffcrim',file,-64,2,(L*2)(*shape))
            for key in (b'CTYPE1',b'CTYPE2'):
                self.call('ffukys',file,key,b'LINEAR',None)
            for key,value in dict(CRPIX1=1,CRPIX2=1,CRVAL1=origin,CRVAL2=0,
                                  CDELT1=scale,CDELT2=1).items():
                self.call('ffukyd',file,key.encode(),value,15,None)
            self.call('ffppr',file,82,1,len(pixels),(D*len(pixels))(*pixels))

def exercise(api,tmp,shape,pixels,scale,origin):
    inp,out = tmp/'native.fits',tmp/'crop.fits'
    api.detector(inp,shape,pixels,scale,origin)
    command = [sys.executable, str(Path(__file__).with_name('relay.py')),
               'cut', str(inp),'5:2,4:2',str(out)]
    receipt = json.loads(subprocess.check_output(command))
    with api.file(out) as file:
        dimensions, actual = api.pixels(file)
        cd, ref = api.numeric(file,'CD1_1'), api.numeric(file,'CRVAL1')
    expected = [pixels[(y-1)*shape[0]+x-1] for y in (4,3,2) for x in (5,4,3,2)]
    assert dimensions == [4,3] and actual == expected and cd == -scale and ref == origin
    return dict(input_shape=shape, output_shape=dimensions, samples=actual,
                CD1_1=cd,CRVAL1=ref,pixel_sha256=receipt['pixel_sha256'])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wfpc2',type=Path,help='Astropy test0.fits, verified by SHA-256')
    args=parser.parse_args()
    api=Reader()
    with tempfile.TemporaryDirectory() as tmp:
        if args.wfpc2:
            digest=hashlib.sha256(args.wfpc2.read_bytes()).hexdigest()
            if digest!=REAL_SHA:
                raise ValueError('WFPC2 fixture SHA-256 mismatch')
            with api.file(args.wfpc2) as file:
                api.call('ffmahd',file,2,C.byref(I()))
                shape,pixels=api.pixels(file)
            # The observation has a different coordinate model. Create a copy
            # using explicit detector-index calibration for this interoperability test.
            result=exercise(api,Path(tmp),shape,pixels,1,1)
            result.update(source_sha256=digest, source_hdu=1,
                          calibration='explicit test detector axes; source sky WCS discarded')
        else:
            result=exercise(api,Path(tmp),[6,4],list(range(24)),1e-80,1e80)
        print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()
