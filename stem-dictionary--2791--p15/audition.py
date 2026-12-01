"""Locate audible model failures and export aligned call-and-response listening clips."""
import argparse
from pathlib import Path
import tempfile
import numpy as np
from scipy.io import wavfile

from audio_io import HOP, digest, read_wav, write_json
from frame_table import read_export
from stems import validate_names


def select_regions(data, report, seconds):
    rate, length = report['rate'], report['samples']
    if not np.isfinite(seconds) or not .05 <= seconds <= 30:
        raise ValueError('clip duration must be 0.05..30 seconds')
    size = min(length, round(rate*seconds))
    starts = np.unique(np.r_[np.arange(0,length-size+1,HOP), length-size])
    ends = starts+size
    centers = np.rint(data[:,0]*rate).astype(int)
    left, right = (np.searchsorted(centers,limits) for limits in (starts, ends))
    # A trailing frame center can lie in padding beyond the last real sample.
    energy = data[:,1]
    def sums(values):
        cumulative = np.r_[0.0, np.cumsum(values)]
        return cumulative[right]-cumulative[left]
    masses = sums(energy)
    if masses.max() <= 0:
        raise ValueError('no audible energy to audition')
    valid = masses >= .05*masses.max()
    metrics = {'ambiguity':data[:,2]}
    if report.get('frame_table_version',1) >= 3:
        metrics['mismatch'] = data[:,3]
    regions = {}
    for name,values in metrics.items():
        scores = np.divide(sums(energy*values),masses,out=np.zeros_like(masses),where=valid)
        best = int(np.argmax(np.where(valid,scores,-np.inf)))
        regions[name] = dict(start_sample=int(starts[best]),end_sample=int(ends[best]),
                             score=float(scores[best]))
    return regions


def montage(clips, rate):
    """Single common gain, 12 ms de-click and 220 ms between examples."""
    gap = np.zeros(round(.220*rate))
    peak = max(float(np.max(np.abs(y))) for _, y in clips)
    gain = min(4, .85/max(peak,1e-12))
    pieces, cues, position = [], [], 0
    for name,y in clips:
        copy = y.copy() * gain
        edge = min(len(copy)//2,round(.012*rate))
        if edge:
            ramp = .5-.5*np.cos(np.linspace(0,np.pi,edge))
            copy[:edge] *= ramp
            copy[-edge:] *= ramp[::-1]
        if pieces:
            pieces.append(gap)
            position += len(gap)
        pieces.append(copy)
        cues.append(dict(role=name,start_sample=position,end_sample=position+len(copy)))
        position += len(copy)
    return np.concatenate(pieces),cues,gain


def audition(export,mix,out,source,seconds=1.,reference=None):
    if out.exists() or out.is_symlink():
        raise ValueError('audition destination exists')
    report,data = read_export(export)
    validate_names(report['names'])
    if source not in report['names']:
        raise ValueError('source absent from report')
    if digest(mix) != report['input_sha256']:
        raise ValueError('mixture hash differs from exported input')
    rate, y = read_wav(mix,report['rate'])
    _,estimate = read_wav(export/f'{source}.wav',rate,require_full_scale=False)
    if len(y) != report['samples'] or len(estimate) != len(y):
        raise ValueError('waveform lengths disagree with report')
    signals = {'mix':y,'estimate':estimate}
    regions = select_regions(data,report,seconds)
    if reference:
        _,truth = read_wav(reference,rate)
        if len(truth) != len(y):
            raise ValueError('reference must match mixture length')
        signals['reference'] = truth
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        stage = Path(td)/'cuts'
        stage.mkdir()
        clips = []
        for mode,r in regions.items():
            (stage/mode).mkdir()
            for name,signal in signals.items():
                part = signal[r['start_sample']:r['end_sample']]
                wavfile.write(stage/mode/f'{name}.wav',rate,part.astype('f4'))
                clips.append((f'{mode}/{name}',part))
        reel,cues,gain = montage(clips,rate)
        wavfile.write(stage/'listen.wav',rate,np.rint(reel*32767).astype('i2'))
        result = dict(source=source,rate=rate,mix_sha256=digest(mix),regions=regions,
                      reference_sha256=digest(reference) if reference else None,
                      montage_gain=gain,montage_cues=cues)
        write_json(stage/'cues.json',result)
        stage.rename(out)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('export','mix','output'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--source',required=True)
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--seconds',type=float,default=1.)
    args = parser.parse_args()
    try:
        result = audition(args.export,args.mix,args.output,args.source,args.seconds,args.reference)
        for name,r in result['regions'].items():
            print(f"{name}: {r['start_sample']/result['rate']:.3f}..{r['end_sample']/result['rate']:.3f} s, score={r['score']:.5f}")
        print(args.output/'listen.wav')
    except (OSError,KeyError,ValueError,TypeError) as error:
        parser.exit(2,f'error: {error}\n')
