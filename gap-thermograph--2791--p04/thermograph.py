"""Measure time above a threshold in interrupted temperature logs. Units: min, °C."""
import argparse
import bisect
import csv
import itertools
import json
import math
import statistics
from pathlib import Path

METHODS = ("hold", "linear", "pchip")
SCENARIOS = ("single", "double", "flat", "touch", "plateau")
HORIZON = 120


class Trace:
    """Exact solution of dT/dt=(ambient-T)/tau on contiguous segments."""

    def __init__(self, initial, schedule, tau):
        if not math.isfinite(tau) or tau <= 0 or not math.isfinite(initial):
            raise ValueError("initial temperature and positive tau must be finite")
        self.tau = tau
        self.parts = []
        self.ends = []
        start = 0
        for a, b, ambient in schedule:
            if not all(map(math.isfinite, (a,b,ambient))) or a != start or b <= a:
                raise ValueError("segments must be contiguous, increasing and start at 0")
            self.parts.append((a,b,ambient,initial))
            self.ends.append(b)
            initial = self._value(a, ambient, initial, b)
            start = b
        if not self.parts:
            raise ValueError("empty thermal schedule")

    def _value(self, a, ambient, initial, t):
        return initial + (ambient-initial) * -math.expm1(-(t-a)/self.tau)

    def at(self, t):
        if not 0 <= t <= self.ends[-1]:
            raise ValueError("time outside thermal schedule")
        a, _, ambient, initial = self.parts[bisect.bisect_left(self.ends,t)]
        return self._value(a, ambient, initial, t)

    def intervals(self, h, lo, hi):
        """Above-threshold intervals, merged at adjacent above-threshold joins."""
        if not (math.isfinite(h) and 0 <= lo <= hi <= self.ends[-1]):
            raise ValueError("invalid thermal window or threshold")
        spans = []
        for a,b,ambient,initial in self.parts:
            l,r = max(a,lo), min(b,hi)
            if r <= l:
                continue
            left = self._value(a,ambient,initial,l)
            right = self._value(a,ambient,initial,r)
            if max(left,right) <= h:
                continue
            if min(left,right) < h:
                cross = a - self.tau * math.log((h-ambient)/(initial-ambient))
                cross = max(l, min(r, cross))
                if left < h:
                    l = cross
                else:
                    r = cross
            if spans and spans[-1][1] == l and self.at(l) > h:
                spans[-1] = (spans[-1][0],r)
            else:
                spans.append((l,r))
        return spans

    def duration(self, h, lo, hi):
        return sum(r-l for l,r in self.intervals(h,lo,hi))


def wave(name, tau):
    if name == "single":
        profile = [(0,24,5), (24,37,15), (37,120,5)]
    elif name == "double":
        profile = [(0,24,5), (24,34,13), (34,50,4), (50,66,14), (66,120,5)]
    elif name == "flat":
        profile = [(0,120,5)]
    elif name == "touch":
        # A pulse lasting tau*log(2) takes 5 halfway to 11, exactly 8.
        turning = tau * math.log(2)
        profile = [(0,turning,11), (turning,120,5)]
    elif name == "plateau":
        return Trace(8, [(0,32,8), (32,48,12), (48,120,5)], tau)
    else:
        raise ValueError(f"unknown scenario {name}")
    return Trace(5, profile, tau)


def derivatives(xs, ys):
    """Shape-preserving Hermite slopes for irregularly spaced knots."""
    widths = [b-a for a,b in zip(xs,xs[1:])]
    sec = [(b-a)/w for a,b,w in zip(ys,ys[1:],widths)]
    if len(sec) == 1:
        return [sec[0],sec[0]]
    def endpoint(w, v, d, e):
        slope = ((2*w+v)*d - w*e)/(w+v)
        if slope*d <= 0:
            return 0.
        if d*e < 0 and abs(slope) > abs(3*d):
            return 3*d
        return slope
    slopes = [endpoint(widths[0],widths[1],sec[0],sec[1])]
    for w,v,d,e in zip(widths,widths[1:],sec,sec[1:]):
        if d*e <= 0:
            slopes.append(0.)
        else:
            p, q = 2*v+w, v+2*w
            slopes.append((p+q)/(p/d+q/e))
    slopes.append(endpoint(widths[-1],widths[-2],sec[-1],sec[-2]))
    return slopes


class Reconstruction:
    def __init__(self, points, method):
        if method not in METHODS or len(points)<2:
            raise ValueError("method must be supported and at least two samples are required")
        self.x, self.y = zip(*points)
        if not all(map(math.isfinite, (*self.x,*self.y))) or any(
                a >= b for a,b in zip(self.x, self.x[1:])):
            raise ValueError("samples must be finite and times strictly increasing")
        self.method = method
        self.slopes = derivatives(self.x,self.y) if method == "pchip" else None

    def crossing_fraction(self, i, h):
        u, v = self.y[i:i+2]
        if h == u:
            return 0.
        if h == v:
            return 1.
        if self.method == "linear" or len(self.x) == 2:
            return (h-u)/(v-u)
        left, right = 0., 1.
        width = self.x[i+1]-self.x[i]
        m, n = self.slopes[i:i+2]
        # Bracketed solve on a monotone cubic. h(z) in Hermite basis.
        for _ in range(54):
            z = (left+right)/2
            residual = (u-h) + z*z*(3-2*z)*(v-u) + width*z*(1-z)*((1-z)*m-z*n)
            if (residual<0) == (u<v):
                left = z
            else:
                right = z
        return (left+right)/2

    def duration(self, h, lo, hi):
        if not (math.isfinite(h) and self.x[0] <= lo <= hi <= self.x[-1]):
            raise ValueError("threshold must be finite and window bracketed by data")
        total = 0.
        for i,(a,b,u,v) in enumerate(zip(self.x,self.x[1:],self.y,self.y[1:])):
            l,r = max(lo,a),min(hi,b)
            if r<=l:
                continue
            if self.method == "hold":
                if u>h:
                    total += r-l
                continue
            if max(u,v) <= h:
                continue
            if min(u,v) < h:
                cross = a + (b-a)*self.crossing_fraction(i,h)
                if u<v:
                    l=max(l,cross)
                else:
                    r=min(r,cross)
            total += max(0.,r-l)
        return total


def estimate(points, method, h, lo, hi):
    return Reconstruction(points,method).duration(h,lo,hi)


def counterexample(length):
    if not math.isfinite(length) or length <= 0:
        raise ValueError("length must be finite and positive")
    visible = [(-1,5),(0,5),(length,5),(length+1,5)]
    return {"visible_flat":visible, "visible_pulse":list(visible),
            "flat_min":0, "pulse_min":length/2, "minimax_lower_min":length/4}


def write_csv(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(fields.split())
        for row in rows:
            writer.writerow([format(v,".10g") if isinstance(v,float) else v for v in row])


def experiment(out):
    """Uniform finite grid. Each window is paired across reconstruction methods."""
    out.mkdir(parents=True,exist_ok=True)
    h = 8.
    rows, samples, h1 = [], [], []
    groups = {}
    h2n = h2bad = 0
    for name,tau,step in itertools.product(SCENARIOS, [4,8,16], [1,2,4]):
        trace = wave(name,tau)
        points = [(t,trace.at(t)) for t in range(0,HORIZON+1,step)]
        samples.extend((name,tau,step,t,y) for t,y in points)
        full_truth = trace.duration(h,0,HORIZON)
        for lo,length in itertools.product([12,20,28,36,48,60,72],[8,16,32,48]):
            hi = lo+length
            observed = [(t,y) for t,y in points if not lo<t<hi]
            spans = trace.intervals(h,lo,hi)
            truth = sum(r-l for l,r in spans)
            left, right = trace.at(lo), trace.at(hi)
            single = len(spans)==1 and (left-h)*(right-h)<0
            hidden = bool(spans) and max(left,right)<h
            h2n += hidden
            errors = {}
            for method in METHODS:
                fit = Reconstruction(observed,method)
                gap = fit.duration(h,lo,hi)
                full = fit.duration(h,0,HORIZON)
                error = gap-truth
                errors[method] = abs(error)
                h2bad += hidden and gap!=0
                missed = sum(fit.duration(h,l,r)==0 for l,r in spans)
                key = (name,tau,step,length,method)
                groups.setdefault(key,[]).append((error,full-full_truth,missed,len(spans)))
                rows.append((name,tau,step,lo,hi,method,len(observed),int(single),int(hidden),
                             truth,gap,error,full_truth,full,full-full_truth,missed,len(spans)))
            if single:
                h1.append((errors['hold'],errors['linear']))
    means = [statistics.mean(item[i] for item in h1) for i in (0,1)]
    diff = [a-b for a,b in h1]
    h1_result = dict(n_windows=len(h1),hold_mae=means[0],linear_mae=means[1],
                     mean_hold_minus_linear_min=statistics.mean(diff),
                     linear_wins=sum(d>1e-9 for d in diff),ties=sum(abs(d)<=1e-9 for d in diff),
                     hold_wins=sum(d< -1e-9 for d in diff),supported=means[1]<means[0])
    report = dict(window_count=len(rows)//3,method_rows=len(rows),threshold_C=h,H1=h1_result,
                  H2=dict(n_windows=h2n,method_estimates=3*h2n,nonzero_estimates=h2bad,
                          supported=h2n>0 and h2bad==0), pair=counterexample(40))
    write_csv(out/"samples.csv","wave tau_min step_min t_min temp_C",samples)
    write_csv(out/"trials.csv","wave tau_min step_min lo_min hi_min method retained single hidden gap_truth_min gap_est_min gap_error_min full_truth_min full_est_min full_error_min missed_fragments true_fragments",rows)
    aggregates = []
    for key,group in sorted(groups.items()):
        err,full,missed,frags = zip(*group)
        aggregates.append((*key,len(err),statistics.mean(err),statistics.mean(map(abs,err)),
                           max(map(abs,err)),statistics.mean(full),statistics.mean(map(abs,full)),
                           sum(missed),sum(frags)))
    write_csv(out/"by_condition.csv","wave tau_min step_min gap_length_min method n mean_gap_error_min gap_mae_min max_gap_abs_min mean_full_error_min full_mae_min missed_fragments true_fragments",aggregates)
    (out/"summary.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action",required=True)
    matrix = subs.add_parser("run",help="run fixed synthetic experiment")
    matrix.add_argument("--out",type=Path,required=True)
    single = subs.add_parser("estimate",help="mask a CSV window and estimate exposure")
    single.add_argument("csv",type=Path,help="CSV columns t_min,temp_C in time order")
    single.add_argument("--window",type=float,nargs=2,required=True,metavar=("START","END"))
    single.add_argument("--threshold",type=float,default=8.)
    pair = subs.add_parser("pair",help="show indistinguishable pulse example")
    pair.add_argument("--length",type=float,default=40)
    args = parser.parse_args()
    try:
        if args.action == "run":
            result = experiment(args.out)
        elif args.action == "pair":
            result = counterexample(args.length)
        else:
            with args.csv.open(encoding="utf-8-sig",newline="") as stream:
                reader = csv.DictReader(stream)
                points = [(float(row['t_min']),float(row['temp_C'])) for row in reader]
            Reconstruction(points,"linear")
            lo,hi = args.window
            if not lo < hi:
                raise ValueError("window must have positive length")
            observed = [(t,y) for t,y in points if not lo<t<hi]
            result = dict(window_min=[lo,hi],threshold_C=args.threshold,retained=len(observed),
                          removed=len(points)-len(observed),duration_min={
                              m:estimate(observed,m,args.threshold,lo,hi) for m in METHODS})
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,csv.Error) as exc:
        parser.exit(2,f"error: {exc}\n")

if __name__ == "__main__":
    main()
