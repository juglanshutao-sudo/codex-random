"""Recreate model and evidence. Run with OPENBLAS_NUM_THREADS=1."""
import csv
import json
import platform
import resource
import sys
import time
from collections import Counter
from pathlib import Path
import numpy as np
from instrument import HIGH, KEYS, LOW, NOTES, T, GATE, dump, freq, render, samples, write_wav
from matcher import analyze, candidate, discrepancy, infer

ROOT = Path(__file__).resolve().parent
EVIDENCE = ROOT / 'evidence'
DEMO = ROOT / 'demo'
SEED, N_TRAIN, N_CAL, N_TEST = 183014, 420, 100, 140


def second_harmonic_probe():
    sine = np.sin(2 * np.pi * freq(57) * T)
    envelope = np.clip(np.minimum(T/.06, 1 - (T-GATE)/.17), 0, 1)
    def filtered_sine(cut):
        y = sine * envelope / np.sqrt(1 + (freq(57)/cut)**8)
        return samples(.58 * y / max(abs(y)))
    a, b = filtered_sine(320), filtered_sine(1900)
    return a.astype(float)/32767, {'cutoff_hz': [320, 1900],
        'max_pcm16_difference_after_level_matching': int(np.max(abs(a.astype(int)-b))),
        'second_harmonic_ratio': analyze(a.astype(float)/32767)[-1]}


def data():
    rng = np.random.default_rng(SEED)
    presets = np.exp(rng.uniform(np.log(LOW), np.log(HIGH), (N_TRAIN+N_CAL+N_TEST, 3)))
    assert len(np.unique(presets, axis=0)) == len(presets)
    ids = rng.permutation(len(presets))
    split = dict(zip(ids, ['train'] * N_TRAIN + ['calibration'] * N_CAL + ['test'] * N_TEST))
    fixtures = {name: [] for name in ('train', 'calibration', 'test')}
    with (EVIDENCE/'splits.csv').open('w', newline='') as handle:
        out = csv.writer(handle)
        out.writerow(['preset_id','split',*KEYS,'take','midi','peak','phase_rad'])
        for i, p in enumerate(presets):
            for take in range(2):
                note = int(rng.choice(NOTES))
                gain = rng.uniform(.18, .86)
                phase = rng.uniform(0, 2*np.pi)
                out.writerow([i,split[i],*p,take,note,gain,phase])
                fixtures[split[i]].append((i,take,p,note,gain,phase))
    return fixtures


def sound(row):
    return samples(render(*row[2:])).astype(float) / 32767.


def main():
    EVIDENCE.mkdir(exist_ok=True)
    DEMO.mkdir(exist_ok=True)
    started = time.perf_counter()
    sine, probe = second_harmonic_probe()
    dump(EVIDENCE/'identifiability.json', probe)
    rows = data()
    start = time.perf_counter()
    X = np.array([analyze(sound(row))[0] for row in rows['train']])
    Y = np.log(np.array([row[2] for row in rows['train']]))
    generation = time.perf_counter() - start
    start = time.perf_counter()
    mean, scale, intercept = X.mean(axis=0), X.std(axis=0), Y.mean(axis=0)
    scale[scale < .0001] = 1
    z = (X-mean)/scale
    # Regularize only the feature weights. The intercept is unconstrained.
    weights = np.linalg.solve(z.T @ z + .9*np.eye(z.shape[1]), z.T @ (Y-intercept))
    model = dict(weights=weights, mean=mean, scale=scale, intercept=intercept)
    fit_seconds = time.perf_counter() - start
    timer = time.perf_counter()
    calibration = [candidate(model, sound(row)) for row in rows['calibration']]
    model['residual_max'] = np.quantile([c[-2] for c in calibration], .975)
    model['second_min'] = np.quantile([c[-1] for c in calibration], .01)
    np.savez_compressed(ROOT/'model.npz', **model)
    cal_seconds = time.perf_counter() - timer
    median = np.median(np.exp(Y), axis=0)
    elapsed, expected, inferred, acceptance, residuals = [], [], [], [], []
    denials = Counter()
    with (EVIDENCE/'held-out.csv').open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['preset_id','take','status','reason',*['actual_'+k for k in KEYS],
                         *['pred_'+k for k in KEYS], 'residual'])
        for row in rows['test']:
            x = sound(row)
            t0 = time.perf_counter()
            result, preview = infer(model, x)
            elapsed.append((time.perf_counter()-t0)*1000)
            ok = result['status']=='matched'
            denials.update(result['reasons'])
            # Ungated predictions are for research diagnostics only.
            pred = [result['preset'][k] for k in KEYS] if ok else candidate(model,x)[0]
            expected.append(row[2])
            inferred.append(pred)
            acceptance.append(ok)
            residuals.append(result['residual'])
            writer.writerow([row[0],row[1],result['status'],' | '.join(result['reasons']),
                             *row[2],*pred,result['residual']])
            if ok and sum(acceptance) == 1:
                dump(DEMO/'truth.json',dict(zip(KEYS,row[2].tolist())) | {'preset_id':row[0],'take':row[1]})
                write_wav(DEMO/'target.wav',x)
                write_wav(DEMO/'reconstruction.wav',preview)
                write_wav(DEMO/'listen-A-then-B.wav',np.r_[x,np.zeros(2400),preview])
                dump(DEMO/'preset.json',result['preset'])
                dump(DEMO/'report.json',result)
    expected, inferred, ok = np.array(expected), np.array(inferred), np.array(acceptance)
    def errors(pred, positions):
        diff = abs(np.asarray(pred)-expected)[positions]
        return dict(zip(KEYS,np.mean(diff,axis=0).tolist()))
    ood = {
        'noise': np.random.default_rng(838).normal(0,.13,len(T)),
        'long_attack': render([330,130,1300],60,.7,.2),
        'ambiguous_sine': sine,
        'chord': (render([60,125,1200],57,.65,.2) + render([60,125,1200],64,.65,.3))/2,
        'silence': np.zeros(len(T))
    }
    challenges = {}
    for name, x in ood.items():
        write_wav(DEMO/(name+'.wav'),x)
        challenges[name] = infer(model,samples(x).astype(float)/32767)[0]
    dump(EVIDENCE/'counterexamples.json',challenges)
    metrics = {'seed':SEED, 'voice':'saw12-lp4-ar-v1', 'ridge_alpha':.9,
      'split_presets':{k:len(v)//2 for k,v in rows.items()},'takes_per_preset':2,
      'num_features':X.shape[1], 'num_coefficients_including_intercept':weights.size + 3,
      'baseline_training_medians':dict(zip(KEYS,median.tolist())),
      'test_count':len(ok),'accepted':int(ok.sum()),'coverage':float(ok.mean()),
      'calibration':{'quantiles':[.975,.01],'residual_max':float(model['residual_max']),
                     'second_ratio_min':float(model['second_min'])},
      'test_mae_all_ungated':errors(inferred,slice(None)), 'test_mae_accepted':errors(inferred,ok),
      'baseline_mae_all':errors(median,slice(None)), 'baseline_mae_same_accepted':errors(median,ok),
      'test_residual_p50_p90':np.percentile(residuals,[50,90]).tolist(),'reject_reasons':dict(denials),
      'cost':{'train_render_and_features_seconds':generation, 'ridge_fit_seconds':fit_seconds,
              'calibration_seconds':cal_seconds,'in_process_warm_inference_ms_p50_p95':np.percentile(elapsed,[50,95]).tolist(),
              'whole_experiment_seconds':time.perf_counter()-started,'model_file_bytes':(ROOT/'model.npz').stat().st_size,
              'linux_process_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              'platform':platform.platform(),'machine':platform.machine(),'numpy':np.__version__,
              'python':sys.version.split()[0],'gpu_used':False}}
    dump(EVIDENCE/'metrics.json',metrics)
    print(json.dumps(metrics,indent=2))
    print('Challenges:', {k:v['status'] for k,v in challenges.items()})


if __name__ == '__main__':
    main()
