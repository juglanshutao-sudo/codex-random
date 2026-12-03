"""Follow-up experiment inspired by review C. Every center uses the same scene and paired noise."""
import argparse
from itertools import product
from pathlib import Path
import numpy as np
from optics import Settings, analyze, clean_frames
from experiment import SEEDS, SPANS, case, write_csv, write_json


def scan(out):
    out.mkdir(parents=True,exist_ok=True)
    centers = sorted(set(range(-180,180,15)) | {-153,27})
    white = np.stack([np.random.default_rng(seed).standard_normal((4,16,24)) for seed in SEEDS])
    groups = list(product(centers,SPANS,(0.,.14)))
    bases, truths, records = [], [], []
    for base_id, (center,span,h) in enumerate(groups):
        raw, truth, _ = clean_frames(Settings(step=102, center=center, span=span, harmonic=h))
        bases.append(raw)
        truths.append(truth)
        for noise in (0., .01):
            for noise_id, seed in enumerate(SEEDS if noise else SEEDS[:1]):
                metrics = analyze(raw+noise*white[noise_id],truth,102)[0]
                records.append(dict(base_id=base_id,noise_id=noise_id,center=center,step=102.,
                                    span=span,harmonic=h,noise=noise,seed=seed,**metrics))
    write_csv(out/'centers.csv',records)
    np.savez_compressed(out/'raw_centers.npz', clean=bases,truth_rad=truths,white=white,
                        base_center_span_h=groups,seeds=SEEDS)
    summary = {'rows':len(records),'noiseless':len(groups),'noisy':len(records)-len(groups)}
    focus = [r for r in records if r['span']==.12 and r['harmonic']==.14 and r['noise']==0]
    summary['harmonic_narrow_noiseless'] = {
        'centers':len(focus),'negative_phase_gains':sum(r['paired_gain_rad']<0 for r in focus),
        'large_step_bias':sum(abs(r['step_error_deg'])>=5 for r in focus),
        'boundary_fits':sum(r['status']=='boundary' for r in focus),
        'negative_with_small_fraction':sum(bool(r['paired_gain_rad']<0 and r['residual_fraction']<.03) for r in focus),
        'min_gain_rad':min(r['paired_gain_rad'] for r in focus),
        'max_gain_rad':max(r['paired_gain_rad'] for r in focus)}
    summary['pure_constant_noiseless_flat_centers_deg'] = [
        r['center'] for r in records if r['noise']==r['harmonic']==r['span']==0 and r['status']=='flat']
    for center,subdir in [(-135,'reference'),(45,'reversal')]:
        case(out/subdir,Settings(step=102,center=center,harmonic=.14,span=.12,noise=0.))
    write_json(out/'findings.json',summary)
    print(summary)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    scan(p.parse_args().out)
