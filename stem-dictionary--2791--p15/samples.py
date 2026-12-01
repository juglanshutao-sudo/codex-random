"""Generate original deterministic full-scale-referenced PCM16 instruments and scores."""
from pathlib import Path
import argparse
import numpy as np
from scipy.io import wavfile
from audio_io import digest, write_json

RATE = 12000
NOTES = {'reed': [55, 57, 60, 62, 64], 'wood': [48, 52, 55, 57, 60],
         'glass': [60, 64, 67, 69, 72]}
# Independent held-out performances: note index, offset seconds, duration, gain.
SCORES = {
    'round': [[(2,0,.65,.75),(1,.72,.42,.62),(3,1.17,.51,.85),(0,1.76,.78,.68),(4,2.6,.52,.72)],
              [(1,.18,.54,.78),(3,.82,.70,.83),(0,1.52,.46,.62),(2,2.02,.84,.87),(4,2.77,.45,.67)],
              [(3,.08,.73,.63),(0,.92,.50,.8),(2,1.56,.82,.76),(4,2.41,.77,.74)]],
    'crossing': [[(0,.10,.70,.75),(4,.87,.63,.83),(2,1.61,.75,.58),(1,2.44,.72,.86)],
                 [(2,.10,.69,.79),(4,.87,.64,.68),(2,1.61,.74,.62),(3,2.44,.70,.76)],
                 [(0,.10,.72,.69),(1,.87,.64,.78),(3,1.61,.77,.82),(2,2.44,.73,.62)]]
}


def voice(label, midi, sec, rng):
    t = np.arange(round(sec * RATE)) / RATE
    freq = 440 * 2 ** ((midi - 69) / 12)
    if label == 'reed':
        ratios, gains, decay, attack = [1,3,5,7], [1,.44,.23,.13], .7, .05
    elif label == 'wood':
        ratios, gains, decay, attack = [1,2,3,4], [1,.48,.19,.08], 5.5, .008
    else:
        ratios, gains, decay, attack = [1,2.72,4.16,5.43], [.67,1,.42,.19], 2.3, .006
    x = np.zeros_like(t)
    for ratio, gain in zip(ratios,gains):
        if freq * ratio < .47 * RATE:
            x += gain * np.sin(2*np.pi*freq*ratio*t + rng.uniform(0,2*np.pi)) * np.exp(-decay*(1+.12*ratio)*t)
    env = np.minimum(1,t/attack) * np.minimum(1,(sec-t)/.06)
    return .24 * x * env / sum(gains)


def pcm(y):
    if np.max(abs(y)) >= .999:
        raise ValueError('synthetic fixture exceeds PCM16 headroom')
    return np.rint(y * 32768).astype('i2')


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(path, RATE, data)
    return digest(path)


def create(root):
    root = Path(root)
    if root.exists():
        raise ValueError('sample destination exists')
    manifest = {'origin':'original additive synthesis; no acoustic recordings', 'rate':RATE,
                'encoding':'mono PCM16', 'training':[], 'cases':{}}
    for j,(label, notes) in enumerate(NOTES.items()):
        for i, note in enumerate(notes):
            seed = 100 + 10*j + i
            path = Path('train',label,f'{note}.wav')
            h = save(root/path, pcm(voice(label,note,.48,np.random.default_rng(seed))))
            manifest['training'].append(dict(path=str(path),midi=note,seed=seed,sha256=h))
    for ci, name in enumerate(['round','crossing','shifted']):
        tracks, events = {}, {}
        score = SCORES['round' if name == 'shifted' else name]
        for j,(label, notes) in enumerate(NOTES.items()):
            x = np.zeros(round(3.3 * RATE))
            events[label] = []
            for i,(idx, start, duration, gain) in enumerate(score[j]):
                midi = notes[idx] + (3 if name == 'shifted' else 0)
                seed = 1000 + ci*100 + j*10 + i
                sound = gain * voice(label,midi,duration,np.random.default_rng(seed))
                offset = round(start * RATE)
                x[offset:offset+len(sound)] += sound
                events[label].append(dict(midi=midi, start_sample=offset, samples=len(sound),gain=gain,seed=seed))
            tracks[label] = pcm(x)
        mix = np.sum(list(tracks.values()), axis=0, dtype='i4')
        assert max(abs(mix)) < 32768
        hashes = {label:save(root/name/'truth'/f'{label}.wav',x) for label,x in tracks.items()}
        hashes['mix'] = save(root/name/'mix.wav', mix.astype('i2'))
        manifest['cases'][name] = {'events':events,'sha256':hashes}
    write_json(root/'manifest.json',manifest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    create(parser.parse_args().output)
