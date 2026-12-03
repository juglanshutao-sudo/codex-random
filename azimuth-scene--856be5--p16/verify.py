"""Independent analytic oracle, CLI failure paths and audio acceptance. No playback device required."""
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

import numpy as np

from azimuth import render_blocks, run, track_arrays

ROOT = Path(__file__).resolve().parent
DEMO = ROOT / "demo"


def evaluate(x, rate, angles, hs, track, size):
    pos = 0
    def read(n):
        nonlocal pos
        pos += n
        return x[pos-n:pos]
    blocks = list(render_blocks(read, len(x), rate, np.array(angles), hs, track, size))
    return np.concatenate([item[0] for item in blocks])


def oracle(x, rate, angles, hs, keys):
    # Here angle data is manually unwrapped, independent of production tracking.
    times, deg, gain = keys
    length = max(map(len, hs))
    pairs = [(a, b if b>a else b+360, i, (i+1)%len(angles)) for i,(a,b) in
             enumerate(zip(angles, [*angles[1:], angles[0]]))]
    y = np.zeros((len(x)+length-1, 2))
    for n in range(len(y)):
        t = n/rate
        direction = np.interp(t, times, deg)%360
        for a,b,lc,rc in pairs:
            nearest = direction if direction>=a else direction+360
            if a <= nearest < b:
                weight = (nearest-a)/(b-a)
                for h,w in [(hs[lc],1-weight),(hs[rc],weight)]:
                    for k,taps in enumerate(h):
                        if 0 <= n-k < len(x):
                            y[n] += taps*w*x[n-k]
                break
        y[n] *= np.interp(t, times, gain)
    return y


def audio(path):
    with wave.open(str(path), "rb") as f:
        assert f.getsampwidth() == 2
        return f.getframerate(), np.frombuffer(f.readframes(f.getnframes()), "<i2").reshape(-1,f.getnchannels())


def main():
    rng = np.random.default_rng(14)
    x = rng.uniform(-.8,.8,37)
    angles = [1,77,185,311]
    hs = [rng.normal(0,.15,(n,2)) for n in (7,1,19,5)]
    times = [.02,.11,.15,.30,.42]
    raw = [350,359,1,42,311]
    gains = [.5,.2,1,.8,.6]
    scene = {"keyframes":[dict(time=t,deg=a,gain=g) for t,a,g in zip(times,raw,gains)]}
    track = track_arrays(scene)
    expected = oracle(x,100,angles,hs,(times,[350,359,361,402,311],gains))
    for size in (1,7,18,53):
        found = evaluate(x,100,angles,hs,track,size)
        error = np.max(abs(expected-found))
        print(f"moving oracle: block={size} frames={len(found)} max_abs_error={error:.3g}")
        assert error < 1e-13
    impulse = evaluate(np.array([1.]),100,angles,hs,([0],[185],[1]),3)
    assert np.max(abs(impulse-hs[2])) < 1e-14
    assert not evaluate(np.zeros(8),100,angles,hs,track,2).any()
    assert track_arrays(dict(keyframes=[dict(time=0,deg=250),dict(time=1,deg=70)]))[1] == [250,430]
    print("static unit impulse, silent source, 180-degree tie: PASS")
    rates, rendered = zip(*(audio(DEMO/name/"stereo.wav") for name in ('travel','left','right')))
    travel,left,right = rendered
    assert np.array_equal(left[:,::-1], right)
    rate, dry = audio(DEMO/"dry.wav")
    assert rates == (rate,rate,rate)
    for name,file in zip(('travel','left','right'),rendered):
        report = json.loads((DEMO/name/'report.json').read_text())
        assert file.shape == (len(dry)+47,2)
        assert report["clipped_channel_samples"] == 0
        assert np.max(abs(file.astype(float))) > 10000
        rms = np.sqrt(np.mean((file.astype(float)/32768)**2, axis=0))
        print(f"{name}: {rate} Hz x {len(file)} frames; RMS L/R {rms[0]:.6f}/{rms[1]:.6f}")
    assert np.array_equal(travel[:int(rate*.65)], left[:int(rate*.65)])
    assert np.array_equal(travel[int(rate*5.35)+1:], right[int(rate*5.35)+1:])
    with TemporaryDirectory() as folder:
        root = Path(folder)
        run(DEMO/"travel.json",root/"second",137)
        _, other = audio(root/"second/stereo.wav")
        max_lsb = abs(travel.astype(int)-other.astype(int)).max()
        print(f"stored PCM, 1024 versus 137 frames/block: max delta {max_lsb} LSB")
        assert max_lsb <= 1
        scene = json.loads((DEMO/"travel.json").read_text())
        scene["bank"] = str(DEMO/"bank.json")
        def reject(label, reason):
            input_path, output = root/"bad.json",root/"invalid"
            input_path.write_text(json.dumps(scene))
            result = subprocess.run([sys.executable, str(ROOT/"azimuth.py"), str(input_path), str(output)],
                                    capture_output=True, text=True)
            print(f"{label}: exit={result.returncode} {result.stderr.strip()}")
            assert result.returncode == 2 and reason in result.stderr and not output.exists()
        scene["source"] = str(DEMO/"left"/"stereo.wav")
        reject("stereo source","expected 1 channel")
        with wave.open(str(root/"mismatch.wav"),"wb") as f:
            f.setparams((1,2,8000,0,"NONE","not compressed"))
            f.writeframes(b'\0\0')
        scene["source"] = str(root/"mismatch.wav")
        reject("mismatched rate","sample rate")
        scene["source"] = str(DEMO/"dry.wav")
        scene["keyframes"][1]["time"] = 0
        reject("same keyframe time","times must increase")
    print("PASS")


if __name__ == "__main__":
    main()
