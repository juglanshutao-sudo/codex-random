"""Run the fixed, deterministic grid described in PROTOCOL.md and export tables."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from rare_count import Counts, ctx, real, readable

NS = (24,48,96)
MEANS = (F(3,5),F(9,5),F(24,5))
LEVELS = tuple(F(i,4) for i in range(5))


def vector(n, mean, h):
    return [mean*(1+3*h)/n]*(n//4) + [mean*(1-h)/n]*(3*n//4)


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    data, groups, primary = [], [], []
    for n in NS:
        for mean in MEANS:
            maxima = []
            for h in LEVELS:
                model = Counts.build(vector(n, mean, h))
                assert model.mean == mean
                pmf = [model.tail(j)-model.tail(j+1) for j in range(n+1)]
                assert sum(pmf)==1 and sum(j*w for j,w in enumerate(pmf))==mean
                assert sum((j-mean)**2*w for j,w in enumerate(pmf))==model.variance
                errors = {"poisson":[], "normal_cc":[]}
                flips = {key:[0,0] for key in errors}
                base = {"n":n,"mean":str(mean),"h":str(h)}
                for k in range(1,n+2):
                    exact, poisson, normal = model.estimates(k)
                    row = dict(base, k=k, exact_fraction=str(exact), exact=readable(real(exact)))
                    for (key, value), delta in zip((("poisson",poisson),("normal_cc",normal)),
                                                   model.errors(k, exact, poisson, normal)):
                        errors[key].append(abs(delta))
                        row[key] = readable(value)
                        row[key+"_error"] = readable(delta)
                        row[key+"_relative_error"] = readable(delta/real(exact)) if exact else None
                        for i,target in enumerate((F(1,100),F(1,20))):
                            flips[key][i] += ((exact>=target)!=(value>=real(target)))
                    data.append(row)
                summary = dict(base,variance=str(model.variance),le_cam_bound=str(model.poisson_bound))
                for key, absolute in errors.items():
                    largest = max(absolute)
                    summary[key+"_max_abs"] = readable(largest)
                    summary[key+"_k"] = absolute.index(largest)+1
                    summary[key+"_flips_1pct"], summary[key+"_flips_5pct"] = flips[key]
                assert max(errors["poisson"]) <= real(model.poisson_bound)
                maxima.append(max(errors["poisson"]))
                groups.append(summary)
            ratio = maxima[-1]/maxima[0]
            primary.append({"n":n,"mean":str(mean),"ratio":readable(ratio),"pass":ratio>=2})
    write_csv(out/"thresholds.csv",data)
    write_csv(out/"profiles.csv",groups)
    result = {"protocol_sha256":hashlib.sha256(Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest(),
              "profiles":len(groups),"thresholds":len(data),"primary":primary,
              "all_pass":all(row["pass"] for row in primary)}
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    result = run(p.parse_args().out)
    print(f"{result['profiles']} profiles, {result['thresholds']} events, H1 all nine: {result['all_pass']}")
