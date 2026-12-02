# P16 independent post-fix recheck

Reviewer /root/p12, 2026-12-01 UTC, frozen source 992bbc23bf112c1140f36a43e308e0d19d834674. Checked the public scene and calibration CLIs plus the original recorded-pressure reproduction. Fresh output directories were outside the project.

**Original coordinate dependence closed.** With identical board-8k pressure bytes and microphone coordinates translated by (0.017,0.023) m, integer power curves match on all 360 angles exactly (maximum difference 0.0). Both winners occupy 21° through 57°. Fractional curves differ by at most 5.56e−16 and both pick 37°. Independently regenerating pressure after translation through the CLI gives maximum differences of 9.11e−15 (integer) and 1.08e−14 (fractional). The measured +0.2457783625724642 rad 420 Hz phase lead matches the physical +0.2457783625724584. Independently steering the recorded whistle DFT gave amplitudes within 1.4e−15 of one at all four known ambiguous angles.

**V3 calibration checked on an original oblique-pilot experiment.** I placed a four-channel array around (1.21, −0.93) m, perturbed every sensor, supplied pilot headings +27° and +128° at 650 Hz, and held out six other bearings. The largest clean relative-coordinate error was 7.50e−16 m. A separately evaluated complex DFT and explicit two-by-two inverse on the exported waveforms recovered the same known geometry. Nominal coordinates incurred 5.67° mean error, clean-pilot calibration 0.00°, and three independent 0 dB noisy pilot trials averaged 2.44°. Three CSV outputs matched byte-for-byte on a repeat with the same seed. Antiparallel headings returned a controlled exit 2.

On the supplied six-scene evidence, `python -B verify.py evidence/classroom` passed. Re-running calibration and its verifier in a fresh directory reproduced 8 clean and 384 noisy held-out evaluations, including the noisy counterexample (−15 dB fitted mean absolute error 24.836°, nominal 5.50°). Conditions remain bin-centered synthetic far-field pilots and single clean test arrivals. The new calibration can worsen bearing estimates at low pilot SNR. Original finding closed; no residual blocker observed in these runs.

<details><summary>Independent calibration reproduction</summary>

Save as check.py and run `python -B check.py /path/to/array-bearings`.

```python
import csv,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
P=Path(sys.argv[1]).resolve()
env=dict(os.environ, MPLCONFIGDIR='/tmp/d87c50-mpl-peer', XDG_CACHE_HOME='/tmp/d87c50-cache-peer')
with tempfile.TemporaryDirectory() as scratch:
    scratch=Path(scratch)
    src=json.loads((P/'examples/classroom.json').read_text())
    nominal=np.array([[1.21,-.93],[1.256,-.924],[1.18,-.879],[1.246,-.867]])
    delta=np.array([[.004,.002],[-.009,.011],[.008,-.006],[.003,-.003]])
    true=nominal+delta
    spec=json.loads((P/'examples/calibration.json').read_text())
    src['arrays']={'custom':nominal.tolist()}
    src['scenes']=[{'id':'off-origin','array':'custom','signal':'chord','angle_deg':41,'fs_hz':8000}]
    spec.update(classroom_sheet='scene.json',template_scene='off-origin',offsets_m=delta.tolist(),
                pilot_hz=650,pilot_angles_deg=[27,128],reference_distance_bound_m=.10,
                target_angles_deg=[-179,-121,-38,12,79,162],pilot_snr_db=[None,0],first_seed=2749,repeats=3)
    (scratch/'scene.json').write_text(json.dumps(src))
    (scratch/'cal.json').write_text(json.dumps(spec))
    def call(out):
        return subprocess.run([sys.executable,'-B','calibration.py',str(scratch/'cal.json'),'--out',str(out)],env=env,cwd=P,capture_output=True)
    out=scratch/'out'
    r=call(out);assert not r.returncode,r.stderr
    rows=list(csv.DictReader((out/'layouts.csv').open()))
    clean=np.array([[float(x['x_m']),float(x['y_m'])] for x in rows if x['snr']=='clean'])
    expected=true-true[0]
    np.testing.assert_allclose(clean,expected,atol=1.e-12,rtol=0)
    # Independent DFT and 2x2 inverse using the actual two raw pilot recordings.
    # A pilot's arbitrary start phase cancels in each channel/reference phase ratio.
    m=np.load(out/'pilots-clean.npy'); n=m.shape[-1]
    coeff=m @ np.exp(-2j*np.pi*650*np.arange(n)/8000)
    projected=np.angle(coeff/coeff[:,:1])*343/(2*np.pi*650)
    angle=np.deg2rad([27,128])
    det=np.sin(angle[1]-angle[0])
    x=(projected[0]*np.sin(angle[1])-projected[1]*np.sin(angle[0]))/det
    y=(np.cos(angle[0])*projected[1]-np.cos(angle[1])*projected[0])/det
    np.testing.assert_allclose(np.column_stack([x,y]),expected,atol=1e-12,rtol=0)
    print('maximum clean coordinate error (m)',float(abs(clean-expected).max()))
    result=list(csv.DictReader((out/'bearings.csv').open()))
    assert len(result)==24
    assert all(float(v['fit_error_deg'])==0 for v in result if v['snr']=='clean')
    for row in csv.DictReader((out/'summary.csv').open()):
        print('pilot',row['pilot'],'nominal MAE',row['mean_nominal_error_deg'],'fitted MAE',row['mean_fit_error_deg'])
    second=scratch/'repeat';assert call(second).returncode==0
    assert all((out/f).read_bytes()==(second/f).read_bytes() for f in ['bearings.csv','layouts.csv','summary.csv'])
    spec['pilot_angles_deg']=[27,207];(scratch/'cal.json').write_text(json.dumps(spec))
    bad=call(scratch/'bad');assert bad.returncode==2 and b'Traceback' not in bad.stderr
    print('three CSV reruns byte-identical; antiparallel pilots rejected with exit 2')
```

</details>
