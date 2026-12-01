"""Reopen a cut, validate its recorded frame mapping and audition its repetition."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import struct
import tempfile
import wave

import numpy as np

from pcm import decode
from search import render, seam


def blend_stats(audio, exported, a, b, fade):
    if not fade:
        return None
    head = audio.samples[a:a+fade].astype(np.float64)
    tail = audio.samples[b-fade:b].astype(np.float64)
    actual = exported.samples[-fade:].astype(np.float64)
    weight = np.linspace(0., 1., fade)[:,None]
    # RMS relative to a linear interpolation of the two uncorrelated powers.
    # The ratio is defined even when a channel is phase-inverted.
    reference = np.sqrt(np.mean((1-weight)*tail**2+weight*head**2, axis=0))
    rms = np.sqrt(np.mean(actual**2, axis=0))
    h = head - head.mean(axis=0)
    t = tail - tail.mean(axis=0)
    norm = np.sqrt(np.sum(h*h,axis=0)*np.sum(t*t,axis=0))
    product = np.sum(h*t,axis=0)
    return dict(rendered_rms_lsb=rms.tolist(), source_power_rms_lsb=reference.tolist(),
                rms_ratio=[float(x/y) if y else None for x,y in zip(rms,reference)],
                centered_correlation=[float(np.clip(x/y,-1,1)) if y else None for x,y in zip(product,norm)])


def write_repeats(data, output, cycles):
    with wave.open(BytesIO(data), 'rb') as reader:
        channels, width, hz, count, *_ = reader.getparams()
        payload = reader.readframes(count)
    size = len(payload)*cycles
    if 36+size+size%2 > 0xffffffff:
        raise ValueError('audition is too large for a classic RIFF/WAVE file')
    # Build a complete file before atomically claiming the new name.
    with tempfile.NamedTemporaryFile(dir=output.parent, prefix='.wavecue-audition-') as temp:
        align = channels*width
        temp.write(struct.pack('<4sI4s4sIHHIIHH4sI', b'RIFF',36+size+size%2,b'WAVE',
                               b'fmt ',16,1,channels,hz,hz*align,align,8*width,b'data',size))
        for _ in range(cycles):
            temp.write(payload)
        if size%2:
            temp.write(b'\0')
        temp.flush()
        os.link(temp.name, output)


def audition(source_bytes, source, bundle, cycles, output):
    if cycles < 2:
        raise ValueError('audition needs at least two cycles')
    if output.exists() or output.is_symlink():
        raise ValueError(f'output already exists: {output}')
    ledger = json.loads((bundle/'ledger.json').read_text(encoding='utf-8'))
    loop = bundle/'loop.wav'
    data = loop.read_bytes()
    try:
        if ledger['format'] != 'wavecue/1' or ledger['input']['sha256'] != sha256(source_bytes).hexdigest():
            raise ValueError('source WAV does not match the ledger')
        if ledger['output']['sha256'] != sha256(data).hexdigest():
            raise ValueError('loop WAV does not match the ledger')
        a,b,fade = (ledger[k] for k in ('source_start','source_end_exclusive','crossfade_frames'))
        if any(type(n) is not int for n in (a,b,fade)) or not (0 <= a < b <= len(source.samples)):
            raise ValueError('invalid recorded source boundaries')
        if not 0 <= 2*fade <= b-a or fade == 1:
            raise ValueError('invalid recorded crossfade')
        out = decode(data)
        if out.rate != source.rate or out.width != source.width or out.channels != source.channels:
            raise ValueError('loop WAV format differs from the source')
        if (len(out.samples) != ledger['output']['frames'] or
                not np.array_equal(out.samples,render(source,a,b,fade).samples)):
            raise ValueError('exported PCM differs from the recorded cut')
    except (KeyError,TypeError,IndexError) as error:
        raise ValueError('invalid WaveCue ledger') from error
    write_repeats(data,output,cycles)
    return dict(cycles=cycles, cycle_frames=len(out.samples), repeat_hz=out.rate/len(out.samples),
                preview_frames=cycles*len(out.samples), rate_hz=out.rate,
                repeat_boundary=seam(out.samples), overlap=blend_stats(source,out,a,b,fade))
