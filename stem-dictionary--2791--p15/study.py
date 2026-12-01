"""Six condition-order permutations and a shareable listening edition for the separation study."""
import argparse
import csv
import itertools
from pathlib import Path
import tempfile

import numpy as np
from scipy.io import wavfile

from audio_io import read_wav, write_json
from audition import audition, montage
from frame_table import read_export
from samples import RATE, pcm, save, voice
from stems import separate
from v0_probe import snr

# Conditions and planned roles were fixed before scoring. MIDI pairs are reed, wood.
PITCH = {'different': (64,48), 'unison': (55,55), 'outside': (76,72)}
BLOCK = round(1.4*RATE)


def render_take(folder, order, take):
    tracks = {n:np.zeros(3*BLOCK) for n in ('reed','wood')}
    recipe = []
    for b, condition in enumerate(order):
        for j,name in enumerate(tracks):
            for note,(offset, length, gain) in enumerate([(.045,.62,.91),(.74,.54,.78)]):
                seed = 24000+100*take+10*b+3*j+note
                start = b*BLOCK+round((offset+.015*j)*RATE)
                pitch = PITCH[condition][j]
                sound = voice(name,pitch,length,np.random.default_rng(seed)) * gain
                tracks[name][start:start+len(sound)] += sound
                recipe.append(dict(source=name,midi=pitch,seed=seed,start_sample=start,
                                   length_samples=len(sound),gain=gain))
    code = {n:pcm(x) for n,x in tracks.items()}
    mix = sum(x.astype('i4') for x in code.values())
    assert np.abs(mix).max() < 32768
    hashes = {n:save(folder/f'{n}.wav',x) for n,x in code.items()}
    hashes['mix'] = save(folder/'mix.wav',mix.astype('i2'))
    return {'order':order, 'events':recipe, 'sha256':hashes}


def run(root,out):
    if out.exists():
        raise ValueError('study output exists')
    out.mkdir(parents=True)
    model = root/'evidence/v1/bench/dictionary.npz'
    archive = root/'evidence/v1/bench/round'
    clips = [('mixture',read_wav(root/'examples/round/mix.wav')[1])]
    clips += [(n+' estimate',read_wav(archive/f'{n}.wav')[1]) for n in ('glass','reed','wood')]
    clips += [('wood reference',read_wav(root/'examples/round/truth/wood.wav')[1])]
    listen,cues,gain = montage(clips,RATE)
    wavfile.write(out/'listening-edition.wav', RATE,np.rint(listen*32767).astype('i2'))
    write_json(out/'listening-edition.json',{'rate':RATE,'common_gain':gain,'cues':cues,
               'origin':'round holdout original synthetic audio, estimates from archived V1 model'})
    rows, ledger, choices = [], [], []
    for take,order in enumerate(itertools.permutations(PITCH)):
        with tempfile.TemporaryDirectory() as td:
            # Keep the full first performance for independent positional and aural checks.
            folder = out/'take-01' if take==0 else Path(td)
            recipe = render_take(folder,order,take)
            ledger.append(recipe)
            export = folder/'stems'
            separate(model,folder/'mix.wav',export)
            report,frames = read_export(export)
            cut = audition(export,folder/'mix.wav',folder/'audition','wood',.8,folder/'wood.wav')
            selected = {}
            for mode,r in cut['regions'].items():
                mid = (r['start_sample']+r['end_sample'])//2
                selected[mode] = order[mid//BLOCK]
            reference = read_wav(folder/'wood.wav')[1]
            estimate = read_wav(export/'wood.wav')[1]
            for b,condition in enumerate(order):
                start, end = b*BLOCK, (b+1)*BLOCK
                # Exclude one half-window at both block boundaries for metric attribution.
                section = (frames[:,0]*RATE >= start+256) & (frames[:,0]*RATE < end-256)
                weights = frames[section,1]
                row = {'take':take+1,'block':b+1,'condition':condition,
                       'wood_snr_db':snr(reference[start:end],estimate[start:end]),
                       'ambiguity':float(np.average(frames[section,2],weights=weights)),
                       'mismatch':float(np.average(frames[section,3],weights=weights))}
                rows.append(row)
            selected.update(take=take+1,worst_wood_snr=min(rows[-3:],key=lambda r:r['wood_snr_db'])['condition'])
            choices.append(selected)
    write_json(out/'performances.json',ledger)
    with (out/'measurements.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    summary = {'per_condition':{},'selected_window_centers':choices}
    for c in PITCH:
        selected = [r for r in rows if r['condition']==c]
        summary['per_condition'][c] = {name:float(np.mean([r[name] for r in selected]))
                                      for name in ('wood_snr_db','ambiguity','mismatch')}
    for metric in ['ambiguity','mismatch']:
        summary[metric+'_hits_worst_wood_snr'] = sum(r[metric]==r['worst_wood_snr'] for r in choices)
    write_json(out/'summary.json',summary)
    print('condition   mean wood SNR dB   ambiguity   residual energy ratio')
    for c,row in summary['per_condition'].items():
        print(f"{c:12} {row['wood_snr_db']:>8.2f}         {row['ambiguity']:.4f}          {row['mismatch']:.4f}")
    print(f"Window centered in worst-SNR block: ambiguity {summary['ambiguity_hits_worst_wood_snr']}/6; mismatch {summary['mismatch_hits_worst_wood_snr']}/6")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(Path(__file__).resolve().parent,parser.parse_args().output)
