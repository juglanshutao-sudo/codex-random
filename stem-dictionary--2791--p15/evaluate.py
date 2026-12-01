"""Re-run the complete offline listening experiment with independent waveform truth."""
import argparse
from pathlib import Path
import shutil
import tempfile
import numpy as np
from audio_io import digest, read_wav, write_json
from stems import separate, train
from v0_probe import snr, static_split


def run(examples, out):
    if out.exists():
        raise ValueError('evaluation destination exists')
    out.mkdir(parents=True)
    model = out / 'dictionary.npz'
    meta = train(examples/'train',model)
    write_json(out/'training.json',meta)
    names = meta['names']
    rows, isolated = [], {}
    for case in ['round','crossing','shifted']:
        mixpath = examples/case/'mix.wav'
        mix = read_wav(mixpath)[1]
        separate(model,mixpath,out/case)
        est = {n:read_wav(out/case/f'{n}.wav')[1] for n in names}
        static = static_split(examples/'train',mix)
        source_sum = np.zeros_like(mix)
        for name in names:
            path = examples/case/'truth'/f'{name}.wav'
            truth = read_wav(path)[1]
            source_sum += truth
            rows.append({'case':case,'source':name,'equal_db':snr(truth,mix/len(names)),
                         'static_db':snr(truth,static[name]),'learned_db':snr(truth,est[name]),
                         'rmse_fs':float(np.sqrt(np.mean((truth-est[name])**2)))})
            if case == 'round':
                folder = out/'isolated'/name
                separate(model,path,folder)
                target = read_wav(folder/f'{name}.wav')[1]
                leakage = sum(np.sum(read_wav(folder/f'{n}.wav')[1]**2) for n in names if n!=name)
                isolated[name] = {'target_snr_db':snr(truth,target),
                                  'off_target_energy_over_input':float(leakage/(truth@truth))}
        np.testing.assert_array_equal(source_sum,mix)
        np.testing.assert_allclose(sum(est.values()),mix,rtol=0,atol=2e-6)
    # Both identities learn the very same solos. Only the first label sounds in the test.
    with tempfile.TemporaryDirectory() as t:
        training = Path(t)/'duplicate'
        for name in ['left_player','right_player']:
            shutil.copytree(examples/'train/reed',training/name)
        duplicate = out/'identical-dictionary.npz'
        train(training,duplicate)
        path = examples/'round/truth/reed.wav'
        ident = separate(duplicate,path,out/'identical')
        reference = read_wav(path)[1]
        left = read_wav(out/'identical/left_player.wav')[1]
        right = read_wav(out/'identical/right_player.wav')[1]
        duplicate_result = {'input':'round/truth/reed.wav','ground_truth':{'left_player':'whole input','right_player':'silence'},
                            'input_sha256':digest(path),'left_snr_db':snr(reference,left),
                            'wrong_source_energy_over_input':float(np.sum(right**2)/np.sum(reference**2)),
                            'ambiguous_energy_fraction':ident['ambiguous_energy_fraction']}
    summary = {'metric':'10 log10(sum(reference^2) / sum((estimate-reference)^2)); no scale alignment',
               'cases':rows,'isolated':isolated,'identical':duplicate_result}
    write_json(out/'metrics.json',summary)
    for row in rows:
        print(f"{row['case']:9} {row['source']:8} equal={row['equal_db']:6.2f} static={row['static_db']:6.2f} learned={row['learned_db']:6.2f} dB")
    for name, row in isolated.items():
        print(f"isolated {name:8} off-target/input={row['off_target_energy_over_input']:.6f}")
    print(f"identical labels: ambiguous={ident['ambiguous_energy_fraction']:.6f}, left SNR={duplicate_result['left_snr_db']:.3f} dB")
    assert all(r['learned_db'] > r['equal_db'] for r in rows if r['case']=='round')
    assert duplicate_result['ambiguous_energy_fraction'] > .99
    assert all(row['off_target_energy_over_input'] < .10 for row in isolated.values())


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('examples',type=Path)
    p.add_argument('output',type=Path)
    a = p.parse_args()
    run(a.examples,a.output)
