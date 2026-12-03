"""Independent far-tail study with exact combinations and high-precision logs."""
import argparse
import csv
from decimal import Decimal as D, getcontext
import itertools
import math
from pathlib import Path
from reproduce import batch

getcontext().prec = 60


def decimal_log_likelihood(counts, n):
    remaining = n
    sizes = []
    for count in counts:
        sizes.append(remaining)
        remaining -= count
    catches = sum(counts)
    exposure = sum(sizes)
    if not catches:
        return D(0)
    p = D(catches)/D(exposure)
    terms = [D(math.comb(r,c)).ln() for r,c in zip(sizes,counts)]
    terms.append(D(catches)*p.ln())
    if exposure > catches:
        terms.append(D(exposure-catches)*(1-p).ln())
    return sum(terms)


def direct_log(counts, n):
    sizes = [n - sum(counts[:i]) for i in range(len(counts))]
    c,e = sum(counts),sum(sizes)
    if not c:
        return 0
    p = c/e
    return (sum(math.log(math.comb(r,x)) for r,x in zip(sizes,counts)) +
            c*math.log(p) + (e-c)*math.log1p(-p))


def write_csv(path, headings, rows):
    with path.open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(headings)
        writer.writerows(rows)


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    cases = [([12,5,3],100),([3,5,12],100),([77,50,37],800),
             ([0,0,2],400),([7,0,0],40),([0,0],25),([77,50,37],164)]
    fits=batch([{"counts":c,"cap":cap} for c,cap in cases])
    convergence=[]
    worst=0.0
    for (counts,cap), res in zip(cases,fits):
        tail=res["tail"]
        for n in [10**6,10**9,10**12]:
            value=decimal_log_likelihood(counts,n)
            error=abs(float(value)-tail["logLimit"])
            convergence.append([str(counts),cap,n,str(value),tail["logLimit"],error,res["status"],
                                tail["status"],*tail["devianceBounds"]])
            if n==10**12:
                worst=max(error,worst)
    assert worst < 1e-7,worst
    assert [r["tail"]["status"] for r in fits]==[
        "excluded","supported","excluded","supported","excluded","unidentified","undetermined"]
    write_csv(out/"tail-convergence.csv",
              ["counts","cap","N","direct_decimal_log_likelihood","analytic_log_limit",
               "abs_error","scanned_status","tail_status","deviance_lower","deviance_upper"],convergence)
    cases=[{"counts":counts,"cap":sum(counts)+extra}
           for counts in itertools.product(range(4),repeat=3) for extra in (0,2,15)]
    bounded=[]
    probes=0
    for case,result in zip(cases,batch(cases)):
        tail=result["tail"]
        counts,cap=case["counts"],case["cap"]
        probe=range(cap+1,501)
        high,n=max((direct_log(counts,n),n) for n in probe)
        delta=high-tail["unseenLogUpper"]
        probes+=len(probe)
        bounded.append([str(counts),cap,tail["unseenLogUpper"],n,high,delta])
        assert delta <= 1e-9, (counts,cap,delta)
    write_csv(out/"tail-envelopes.csv",["counts","cap","analytic_log_upper","worst_N",
              "largest_probed_log_likelihood","excess_over_bound"],bounded)
    print(f"{len(convergence)} Decimal comparisons; max |ell(10^12)-ell_inf| = {worst:.4g}")
    print(f"{len(cases)} search settings; {probes} independent unseen points; maximum upper-bound violation = {max(r[-1] for r in bounded):.3g}")
    for case,res in zip(convergence[::3],fits):
        print(f"{case[0]} cap={case[1]} scanned={res['status']}, tail={res['tail']['status']}, deviance bounds={res['tail']['devianceBounds']}")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
