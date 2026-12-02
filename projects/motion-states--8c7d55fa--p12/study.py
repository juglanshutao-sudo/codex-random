"""Fixed protocol for the synthetic and measured holdout experiments."""
import argparse
from pathlib import Path
import platform

import numpy as np

from engine import fit, infer, mixture_infer, viterbi
from records import digest, json_text, observations, write_csv

ROOT = Path(__file__).resolve().parent


def compressor(seed, n, stay=.91, shift=0):
    rng = np.random.default_rng(seed)
    states = [int(rng.integers(3))]
    for _ in range(1,n):
        previous = states[-1]
        states.append(previous if rng.random() < stay else (previous + int(rng.integers(1,3))) % 3)
    truth = np.array(states)
    x = np.round(rng.normal(12 + 6*truth + shift, 3.8), 4)
    return x, truth


def generate_examples(directory):
    directory.mkdir(exist_ok=True, parents=True)
    for name, seeds, n in [("train",[101,102,103],288),("holdout",[401],192)]:
        rows = []
        for seed in seeds:
            x, truth = compressor(seed, n)
            rows.extend(dict(sequence=f"shift-{seed}", tick=t, value=float(v)) for t,v in enumerate(x))
            if name == 'holdout':
                write_csv(directory/"compressor-log.csv",["sequence","tick","true_state"],
                          (dict(sequence=f"shift-{seed}",tick=t,true_state=int(v)) for t,v in enumerate(truth)))
        write_csv(directory/f"compressor-{name}.csv",["sequence","tick","value"],rows)


def parameters(name, train):
    model, info = fit(train, seed=17)
    gmm, ginfo = fit(train, seed=17, iid=True)
    return model, gmm, {"dataset":name,"hmm":model.to_dict(),"hmm_fit":info,
                       "gmm":gmm.to_dict(),"gmm_fit":ginfo}


def judge(model, gmm, series, truth):
    ll, posterior, _ = infer(model, series)
    gll, independent = mixture_infer(gmm, series)
    path = viterbi(model, series)
    marginal = posterior.argmax(axis=1)
    confidence = posterior.max(axis=1)
    flags = confidence < .8
    errors = marginal != truth
    return dict(n=len(series), acc_map=float(np.mean(~errors)), acc_viterbi=float(np.mean(path == truth)),
                acc_gmm=float(np.mean(independent.argmax(axis=1)==truth)),
                mean_log_hmm=ll/len(series), mean_log_gmm=gll/len(series), mean_confidence=float(np.mean(confidence)),
                low_n=int(flags.sum()), low_error=int(errors[flags].sum()), high_error=int(errors[~flags].sum()),
                decoder_disagreements=int(np.sum(path!=marginal)))


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    synthetic = [compressor(seed,288)[0] for seed in [101,102,103]]
    model, gmm, synth_info = parameters("compressor-sim-v1",synthetic)
    trials = []
    for condition, stay, shift in [("persistent",.91,0),("iid",1/3,0),("shifted",.91,6)]:
        for seed in range(401,413):
            series, truth = compressor(seed,192,stay,shift)
            trials.append(dict(condition=condition,seed=seed,**judge(model,gmm,series,truth)))
    write_csv(out/"synthetic-trials.csv",list(trials[0]),trials)
    aggregate = {}
    for condition in ("persistent","iid","shifted"):
        rows = [r for r in trials if r["condition"] == condition]
        stats = {s:float(np.mean([r[s] for r in rows])) for s in ("acc_map","acc_viterbi","acc_gmm",
                "mean_log_hmm","mean_log_gmm","mean_confidence")}
        low_n = sum(r["low_n"] for r in rows)
        n = sum(r["n"] for r in rows)
        stats.update(low_fraction=low_n/n,
                     low_error_rate=sum(r["low_error"] for r in rows)/low_n if low_n else None,
                     high_error_rate=sum(r["high_error"] for r in rows)/(n-low_n) if n>low_n else None,
                     map_gmm_wins=sum(r["acc_map"] > r["acc_gmm"] for r in rows))
        aggregate[condition] = stats
    train = observations(ROOT/"examples/steel-train.csv")
    holdout = observations(ROOT/"examples/steel-holdout.csv")
    model, gmm, steel_info = parameters("UCI-851-first21days",[x for _,x in train.values()])
    field = []
    for day,(ticks, x) in holdout.items():
        ll, posterior, _ = infer(model,x)
        gll, _ = mixture_infer(gmm,x)
        states = viterbi(model,x)
        flags = posterior.max(axis=1) < .8
        field.append(dict(day=day,n=len(x),hmm_ll_per_sample=ll/len(x),gmm_ll_per_sample=gll/len(x),
                          low_n=int(flags.sum()), transitions=int(np.sum(np.diff(states)!=0)),
                          state0=int(np.sum(states==0)),state1=int(np.sum(states==1)),state2=int(np.sum(states==2))))
    write_csv(out/"steel-days.csv",list(field[0]),field)
    aggregate["steel"] = {key:float(np.mean([r[key] for r in field])) for key in ("hmm_ll_per_sample","gmm_ll_per_sample")}
    aggregate["steel"]["days_hmm_better"] = sum(r["hmm_ll_per_sample"]>r["gmm_ll_per_sample"] for r in field)
    manifest = {"python":platform.python_version(), "numpy":np.__version__, "generative_protocol":"compressor-sim-v1",
                "sha256":{p.name:digest(p.read_bytes()) for p in sorted((ROOT/"examples").glob("*.csv"))}}
    for name, obj in [("aggregate",aggregate),("synthetic-fit",synth_info),("steel-fit",steel_info),("manifest",manifest)]:
        (out/f"{name}.json").write_text(json_text(obj),encoding="utf-8")
    print(json_text(aggregate))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=["examples","run"])
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    if args.operation == "examples":
        generate_examples(args.directory)
    else:
        run(args.directory)
