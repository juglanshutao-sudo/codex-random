"""Replay the three independent review challenges; prints versioned evidence."""
import argparse
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import analyze
from uniform_phase import solve_uniform


def v2():
    h, phi, sd = 5, 0.17, 0.075
    report, cells = analyze("mixture", h, phi, sd)
    origin_moment = math.fsum(c["q"]**2*c["mass"] for c in cells)
    origin_mean = math.fsum(c["q"]*c["mass"] for c in cells)
    mu = math.sqrt(1-sd*sd)
    boundary = (phi-0.5)*h
    p_left = sum(0.25*math.erfc((m-boundary)/(math.sqrt(2)*sd)) for m in [-mu,mu])
    # The right bin carries less than 2e-216 mass in this challenge.
    reference = h*h*p_left*(1-p_left)
    rel = abs(report["rounded_variance"]-reference)/reference
    assert rel < 1e-8
    phases = [0.0, 0.5]
    literature = []
    for phase in phases:
        h0 = math.sqrt(3)/2
        s,_ = analyze("uniform", h0, phase)
        expected = h0*h0*(1/6 if phase==0 else -1/12)
        assert abs(s["raw_bias"]-expected) < 5e-15
        literature.append(dict(phase=phase, raw_bias=s["raw_bias"], theoretical_bias=expected))
    return dict(frozen_sha="56949631ef0c2dc276ecfa8d570ecc3e864dd726",
                mixture=dict(step=h,phase=phi,peak_sd=sd),
                v1_origin_subtraction=origin_moment-origin_mean**2,
                v2_centered=report["rounded_variance"],
                independent_two_bin_value=reference,relative_error=rel,
                section_7_2_replications=literature)


def direct_score(h, phase):
    # Independent reference: enumerate in physical coordinates and centre
    # direct interval-overlap masses (without using the polynomial solver).
    width = 2*math.sqrt(3)
    bound = math.ceil(width/(2*h))+2
    points = []
    for k in range(-bound, bound+1):
        q = (k+phase)*h
        a, b = max(q-h/2,-width/2), min(q+h/2,width/2)
        if b>a:
            points.append((q,(b-a)/width))
    mean = math.fsum(q*p for q,p in points)
    return math.fsum((q-mean)**2*p for q,p in points)-1-h*h/24


def v3():
    h = 0.64
    coarse = [direct_score(h,i/32) for i in range(32)]
    fine = [direct_score(h,i/512) for i in range(513)]
    brackets = [(i/512,(i+1)/512) for i in range(512) if fine[i]*fine[i+1]<0]
    roots, regions = solve_uniform(h)
    assert len(roots)==len(brackets)==4 and min(coarse)>0
    ref_roots = []
    for (left,right), row in zip(brackets, roots):
        a,b = left,right
        while b-a > 4e-15:
            mid = (a+b)/2
            if direct_score(h,a)*direct_score(h,mid)<=0:
                b=mid
            else:
                a=mid
        root=(a+b)/2
        assert abs(root-row["phase"])<2e-13
        ref_roots.append(root)
    max_bias_error = 0
    for n in range(1,81):
        step = 2*math.sqrt(3)/n
        for d in (0,.01,.125,(1-math.sqrt(.5))/2,.25,.5,.785,.9375):
            pred = step**2*(d*(1-d)-1/12)
            measured = analyze("uniform",step,((n+1)/2+d)%1)[0]["raw_bias"]
            max_bias_error=max(max_bias_error,abs(pred-measured))
        expected = sorted((((n+1)/2+d)%1) for d in ((1-math.sqrt(.5))/2, (1+math.sqrt(.5))/2))
        found,_=solve_uniform(step)
        assert len(found)==2 and max(abs(r["phase"]-q) for r,q in zip(found,expected))<1e-13
    assert max_bias_error<2e-14
    return dict(hidden_step=h,coarse_corrected=sum(s>0 for s in coarse),
                fine_raw=sum(s<0 for s in fine[:-1]),fine_brackets=brackets,
                analytic_phases=[r["phase"] for r in roots], direct_overlap_phases=ref_roots,
                raw_winning_fraction=sum(r["phase_fraction"] for r in regions if r["winner"]=="raw"),
                integer_cell_count_range=[1,80], closed_form_bias_cases=640,
                max_closed_form_bias_error=max_bias_error,integer_grid_roots_tested=160)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=["v2","v3"])
    print(json.dumps(v2() if parser.parse_args().stage=="v2" else v3(),indent=2))
