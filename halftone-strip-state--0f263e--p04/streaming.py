"""Binary Netpbm stripe reader/writer. No full-frame source or dots allocation."""
import hashlib
import json
import os

import numpy as np

from raster import make_checkpoint, read_state, restore_checkpoint, scan
from safe_outputs import output_group


WHITESPACE = b' \t\r\n\v\f'
HASH_BLOCK = 65536


def skip_comment(stream):
    while True:
        ch = stream.read(1)
        if ch in (b'', b'\n', b'\r'):
            return ch


def header(stream):
    tokens = []
    while len(tokens) < 4:
        ch = stream.read(1)
        if not ch:
            raise ValueError('incomplete P5 header')
        if ch in WHITESPACE:
            continue
        if ch == b'#':
            skip_comment(stream)
            continue
        token = bytearray(ch)
        while True:
            ch = stream.read(1)
            if ch == b'#':
                ch = skip_comment(stream)
                break
            if not ch or ch in WHITESPACE:
                break
            token.extend(ch)
            if len(token)>32:
                raise ValueError('invalid or oversized P5 header token')
        tokens.append(bytes(token))
    magic,width,height,maximum = tokens
    if magic!=b'P5' or not width.isdigit() or not height.isdigit() or maximum!=b'255':
        raise ValueError('expected a single raw P5 grayscale image with maxval 255')
    w,h = int(width),int(height)
    if w<1 or h<1 or not ch:
        raise ValueError('invalid P5 dimensions or header terminator')
    data_size=os.fstat(stream.fileno()).st_size-stream.tell()
    if ch==b'\r' and data_size==w*h+1 and stream.read(1)==b'\n':
        data_size-=1
    if data_size!=w*h:
        raise ValueError('P5 raster length differs from declared image dimensions')
    return h,w,stream.tell()


def fingerprint(stream):
    digest=hashlib.sha256()
    while block:=stream.read(HASH_BLOCK):
        digest.update(block)
    return digest.hexdigest()


def render(path, dest, resume=None, until=None, state_out=None, block_rows=32):
    if not 1<=block_rows<=1024:
        raise ValueError('block rows must be between 1 and 1024')
    with output_group([path,resume],[dest,state_out]) as outputs, path.open('rb') as source:
        h,w,data_start=header(source)
        # Bind the checkpoint to all source samples, including unprocessed rows.
        digest=fingerprint(source)
        start,row=restore_checkpoint((h,w),digest,read_state(resume)) if resume else (0,None)
        end=h if until is None else until
        if not 0<=start<end<=h:
            raise ValueError(f'require start < end <= {h}, got [{start}, {end})')
        source.seek(data_start+start*w)
        peak_rows=0
        with outputs[dest].open('wb') as output:
            output.write(f'P4\n{w} {end-start}\n'.encode('ascii'))
            for offset in range(start,end,block_rows):
                size=min(block_rows,end-offset); raw=source.read(size*w)
                if len(raw)!=size*w:
                    raise ValueError('input ended inside a stripe')
                samples=np.frombuffer(raw,dtype='uint8').reshape(size,w)
                dots,row=scan(samples,0,size,row,origin=offset)
                # PBM bits encode black as 1; unused right-padding bits are zero.
                output.write(np.packbits(1-dots,axis=1).tobytes())
                peak_rows=max(peak_rows,size)
        if state_out:
            state=make_checkpoint((h,w),digest,end,row)
            outputs[state_out].write_text(json.dumps(state,indent=2)+'\n')
    return dict(width=w,height=h,first_row=start,end_exclusive=end,peak_block_rows=peak_rows,
                source_sha256=digest,hash_block_bytes=HASH_BLOCK)
