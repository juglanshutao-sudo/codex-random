"""Freeze on the original design, then measure paired frequency/noise shifts."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import shutil

import numpy as np

from diagnostics import compressed_csv, new_directory, tune
from experiment import SPECS, bootstrap, make_data, predict
from pitch import ATTENUATIONS, FAMILIES, HOP, NFRAMES, RATE, SNRS, WINDOW, analyze, cents_and_events
from score import read_model

PITCH_PAIRS = ((110, 130), (155, 185), (220, 260), (310, 360))
REFERENCE_MODEL = Path(__file__).parent/"evidence/main/model.json"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(out):
    # Nothing from the shifts is loaded or generated during fitting.
    meta, _, X, _, y = make_data()
    seed = np.array([m[4] for m in meta])
    train = np.broadcast_to((seed<6)[:,None], y.shape)
    ordinary, trials = tune(X,y,train,~train,SPECS["all"])
    (out/"ordinary.json").write_text(json.dumps(ordinary, indent=2)+"\n")
    shutil.copyfile(REFERENCE_MODEL, out/"odd.json")
    hashes = {name:digest(out/(name+".json")) for name in ("ordinary","odd")}
    (out/"manifest.json").write_text(json.dumps({"schema":1, "sha256":hashes,
        "ordinary_dev_brier":trials, "source_clips":len(meta),
        "odd_original_sha256":digest(REFERENCE_MODEL)},indent=2)+"\n")
    return hashes


def load_models(path):
    manifest = json.loads((path/"manifest.json").read_text())
    if manifest.get("schema") != 1:
        raise ValueError("unsupported model manifest")
    for n in ("ordinary","odd"):
        if digest(path/(n+".json")) != manifest["sha256"][n]:
            raise ValueError("frozen file digest mismatch: "+n)
    if manifest["sha256"]["odd"] != digest(REFERENCE_MODEL):
        raise ValueError("odd model differs from V1 artifact")
    ordinary = json.loads((path/"ordinary.json").read_text())
    if ordinary["cols"] != list(SPECS["all"]):
        raise ValueError("ordinary feature columns do not match V1")
    return {"ordinary":ordinary,"odd":read_model(path/"odd.json")}, manifest["sha256"]


def components(family, pitch_index, snr, odd_db, repeat):
    """The two fundamental conditions share 24 phases and the same noise draw."""
    rng = np.random.default_rng([93017,FAMILIES.index(family),pitch_index,snr,-odd_db,repeat])
    length = WINDOW+(NFRAMES-1)*HOP
    times = np.arange(length)/RATE
    phases = rng.uniform(0,2*np.pi,24)
    white = rng.normal(size=length)
    freq = np.fft.rfftfreq(length,d=1/RATE)
    weights = np.zeros_like(freq)
    weights[1:] = 1/np.sqrt(freq[1:])
    pink = np.fft.irfft(np.fft.rfft(white)*weights,n=length)
    noises = [a / np.sqrt(np.mean(a**2)) for a in (white,pink)]
    clean_signals = []
    for f0 in PITCH_PAIRS[pitch_index]:
        k = np.arange(1,min(24,int((RATE/2-1)//f0))+1)
        f = k*f0
        if family == "inverse":
            amp = 1/k
        elif family == "inverse_square":
            amp = 1/k**2
        elif family == "exponential":
            amp = np.exp(-k/4)
        else:
            amp = (0.15+np.exp(-0.5*((f-690)/160)**2)+0.7*np.exp(-0.5*((f-1700)/270)**2))/np.sqrt(k)
        amp[k%2==1] *= 10**(odd_db/20)
        clean_signals.append((amp[:,None]*np.sin(2*np.pi*f[:,None]*times+phases[:len(k),None])).sum(0))
    return clean_signals,noises


def evaluate(models_dir, out):
    models, hashes = load_models(models_dir)
    factors = list(itertools.product(FAMILIES,range(4),SNRS,ATTENUATIONS,range(3)))
    families = np.array([m[0] for m in factors])
    levels = ("known_white","known_pink","interpolated_white","interpolated_pink")
    squared = {model:np.zeros((len(factors),4)) for model in models}
    events = np.zeros((4,2),dtype=int)
    with compressed_csv(out/"shift-frames.csv.gz") as w:
        w.writerow(["unit_id","family","pitch_pair","snr_db","odd_db","repeat","condition","f0",
                    "end_ms","estimate_hz","event","p_ordinary","p_odd"])
        for i,(family,pitchidx,snr,odd,rep) in enumerate(factors):
            clean,noises = components(family,pitchidx,snr,odd,rep)
            for ip,f0 in enumerate(PITCH_PAIRS[pitchidx]):
                loudness = np.sqrt(np.mean(clean[ip]**2))*10**(-snr/20)
                for ino, noise in enumerate(noises):
                    condition = 2*ip+ino
                    _, f, X, valid = analyze(clean[ip]+loudness*noise)
                    if not valid.all():
                        raise ValueError("unexpected silent frame")
                    cents, y = cents_and_events(f, f0)
                    events[condition] += [(y & (cents>0)).sum(),(y & (cents<0)).sum()]
                    probs = {}
                    for name,model in models.items():
                        probs[name] = predict(model,X)
                        squared[name][i,condition] = np.mean((probs[name]-y)**2)
                    for j in range(NFRAMES):
                        w.writerow([i,family,pitchidx,snr,odd,rep,levels[condition],f0,64+10*j,
                                    f"{f[j]:.8f}",int(y[j]),f"{probs['ordinary'][j]:.9g}",
                                    f"{probs['odd'][j]:.9g}"])
    stats,paired = {},{}
    for c,name in enumerate(levels):
        delta = squared["ordinary"][:,c]-squared["odd"][:,c]
        count = int(events[c].sum())
        stats[name] = {"clips":len(factors),"frames":len(factors)*NFRAMES,
                       "events":count,"event_rate":count/(len(factors)*NFRAMES),
                       "octave_up":int(events[c,0]),"octave_down":int(events[c,1]),
                       "brier":{n:float(err[:,c].mean()) for n,err in squared.items()},
                       "ordinary_minus_odd":float(delta.mean()),"bootstrap_95":bootstrap(delta,families)}
    for name,err in squared.items():
        contrasts = {}
        for before,after in ((0,1),(2,3),(0,2),(1,3)):
            delta = err[:,after]-err[:,before]
            contrasts[f"{levels[after]} minus {levels[before]}"] = {
                "brier_change":float(delta.mean()),"bootstrap_95":bootstrap(delta,families)}
        paired[name] = contrasts
    result = {"model_sha256":hashes, "units":len(factors),"clips":len(factors)*4,
              "frames":len(factors)*4*NFRAMES,"conditions":stats,"paired":paired}
    (out/"shifts.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation",required=True)
    sub.add_parser("freeze").add_argument("--out",type=Path,required=True)
    ev = sub.add_parser("evaluate")
    ev.add_argument("--models",type=Path,required=True)
    ev.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    try:
        with new_directory(args.out) as target:
            result = freeze(target) if args.operation=="freeze" else evaluate(args.models,target)
        print(json.dumps(result))
    except (FileNotFoundError,ValueError,KeyError) as err:
        parser.error(str(err))
