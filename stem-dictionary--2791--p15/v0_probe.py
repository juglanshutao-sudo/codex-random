"""Static mean-spectrum baseline. No time-varying activation estimates."""
import argparse
from pathlib import Path
import numpy as np
from audio_io import read_wav, transform, invert, write_json


def static_split(training, mix):
    labels, profiles = [], []
    for folder in sorted(Path(training).iterdir()):
        rows = []
        for wav in sorted(folder.glob('*.wav')):
            y = read_wav(wav)[1]
            spec = np.abs(transform(y))
            rows.append(spec.mean(axis=1))
        profiles.append(np.mean(rows,axis=0))
        labels.append(folder.name)
    power = np.array(profiles)**2
    masks = power / np.maximum(power.sum(axis=0), 1e-24)
    mixspec = transform(mix)
    return {name:invert(mask[:,None]*mixspec,len(mix)) for name,mask in zip(labels,masks)}


def snr(ref, est):
    return float(10*np.log10(np.sum(ref**2)/max(1e-30,np.sum((ref-est)**2))))


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('examples',type=Path)
    args.add_argument('results',type=Path)
    a = args.parse_args()
    results = {}
    for case in ('round','crossing','shifted'):
        mix = read_wav(a.examples/case/'mix.wav')[1]
        estimates = static_split(a.examples/'train',mix)
        rows = {}
        for label, est in estimates.items():
            ref = read_wav(a.examples/case/'truth'/f'{label}.wav')[1]
            rows[label] = {'equal_snr_db':snr(ref,mix/len(estimates)), 'static_snr_db':snr(ref,est)}
        results[case] = rows
    write_json(a.results,results)
    print(a.results.read_text())
