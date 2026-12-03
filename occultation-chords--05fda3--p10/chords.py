#!/usr/bin/env python3
"""Screen a finite ellipse family against local stellar occultation tracks."""
import argparse
import bisect
import csv
from datetime import datetime, timedelta
import itertools
import json
import math
from pathlib import Path
import sys

PARAMS = ("f", "g", "a", "b", "angle_deg")
LIMIT = 300_000


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"expected finite number, got {x!r}")
    return float(x)


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC timestamp must include date, time and Z")
    if "T" not in value:
        raise ValueError("UTC timestamp requires T")
    return datetime.fromisoformat(value)


def pair(x):
    if not isinstance(x, list) or len(x) != 2:
        raise ValueError("expected a pair")
    return tuple(map(number, x))


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load_event(raw):
    need(raw["axes"] == "f-east,g-north:km" and raw["velocity_convention"] == "station-minus-shadow:km/s",
         "unrecognized frame or sign convention")
    epoch = utc(raw["epoch_utc"])
    need(isinstance(raw["event"], str) and raw["event"].strip(), "missing event title")
    candidates = []
    for key in PARAMS:
        vals = raw["grid"][key]
        need(isinstance(vals, list) and vals, f"empty grid axis {key}")
        axis = [number(x) for x in vals]
        need(len(set(axis)) == len(axis), f"duplicate grid value {key}")
        if key in ("a", "b"):
            need(min(axis) > 0, "semiaxes must be positive")
        if key == "angle_deg":
            need(min(axis) >= 0 and max(axis) < 180, "angle in [0,180)")
        candidates.append(axis)
    need(math.prod(map(len, candidates)) <= LIMIT, f"grid exceeds {LIMIT} tuples")
    need(max(candidates[2]) >= min(candidates[3]), "no a >= b in grid")
    stations = []
    names = set()
    for s in raw["stations"]:
        name = s["id"]
        site = s.get("site", name)
        need(all(isinstance(x,str) and x.strip() for x in (name,site)), "station and site names must be nonempty text")
        need(name not in names, "duplicate station ID")
        names.add(name)
        p, v = pair(s["fg_km"]), pair(s["relative_km_s"])
        need(math.hypot(*v) > 0, f"{name} needs nonzero relative velocity")
        shift = number(s["clock_add_s"])
        station = dict(id=name, site=site, p=p, v=v, shift=shift, kind=s["kind"])
        if s["kind"] == "positive":
            obs = [(utc(x)-epoch).total_seconds() for x in s["contacts_utc"]]
            err = pair(s["tolerance_s"])
            need(len(obs) == 2 and obs[0] < obs[1] and min(err) >= 0, f"{name} contact order/tolerance")
            station.update(obs=[t+shift for t in obs], err=err, raw=s["contacts_utc"])
        elif s["kind"] == "negative":
            threshold = number(s["detect_s"])
            need(threshold > 0, "detect_s must be positive")
            frames = [pair(x) for x in s["live_s"]]
            need(all(a < b for a,b in frames), "exposure must have positive duration")
            need(all(b <= c for (_,b),(c,_) in zip(frames,frames[1:])), "exposures must be ordered and disjoint")
            frames = [(a+shift,b+shift) for a,b in frames]
            station.update(threshold=threshold, frames=frames, ends=[b for _,b in frames])
        else:
            raise ValueError(f"{name}: unknown station kind")
        stations.append(station)
    need(stations, "no stations")
    return candidates, stations, epoch


def roots(station, model):
    """Closest approach in unit-circle coordinates; avoids distant-origin cancellation."""
    f,g,a,b,angle = model
    co, si = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    x,y = station["p"][0]-f, station["p"][1]-g
    u,v = station["v"]
    x,y = (co*x+si*y)/a, (-si*x+co*y)/b
    u,v = (co*u+si*v)/a, (-si*u+co*v)/b
    speed = math.hypot(u,v)
    along, across = (x*u+y*v)/speed, (x*v-y*u)/speed
    if abs(across) >= 1:
        return None
    half = math.sqrt((1-abs(across))*(1+abs(across)))
    return (-along-half)/speed, (-along+half)/speed


def contact_delta(predicted, recorded, error):
    residual=predicted-recorded
    return residual-error,residual+error


def exposure_delta(left,right,a,b,threshold):
    """Closed clock-shift interval that yields at least threshold overlap."""
    if min(right-left,b-a)<threshold:
        return None
    return left+threshold-b,right-threshold-a


def assess(station, model):
    times = roots(station, model)
    if station["kind"] == "positive":
        if times is None:
            return "no-crossing"
        for key, pred, actual, error in zip(("ingress","egress"),times,station["obs"],station["err"]):
            lo,hi=contact_delta(pred,actual,error)
            if not lo<=0<=hi:
                return f"{key} residual={pred-actual:+.6f}s"
    elif times:
        start,end = times
        frames = station["frames"]
        for i in range(bisect.bisect_right(station["ends"],start),len(frames)):
            a,b = frames[i]
            if a >= end:
                break
            duration = min(b,end)-max(a,start)
            blocked=exposure_delta(start,end,a,b,station["threshold"])
            if blocked and blocked[0]<=0<=blocked[1]:
                return f"live frame {i+1} [{a:.6f},{b:.6f}] overlap={duration:.6f}s"
    return ""


def point(station,t):
    return [x+t*v for x,v in zip(station["p"],station["v"])]


def models_in_grid(axes):
    for model in itertools.product(*axes):
        if model[2] >= model[3] and (model[2] != model[3] or model[4] == axes[4][0]):
            yield model


def run(raw, out):
    axes, stations, epoch = load_event(raw)
    pos = [s for s in stations if s["kind"] == "positive"]
    neg = [s for s in stations if s["kind"] == "negative"]
    grouped = {s["site"] for s in stations}
    omitted = dict.fromkeys(sorted(grouped),0)
    hits = {s["id"]:0 for s in neg}
    pos_count = total = 0
    survivors = []
    out.mkdir(parents=True,exist_ok=True)
    with (out/"screen.tsv").open("w",encoding="utf-8",newline="") as audit:
        table = csv.writer(audit,delimiter="\t")
        table.writerow((*PARAMS,"status","station evidence"))
        for model in models_in_grid(axes):
            total += 1
            fails = [(s,reason) for s in stations if (reason := assess(s,model))]
            failed_sites = {s["site"] for s,reason in fails}
            if not failed_sites:
                survivors.append(model)
            for site in omitted:
                if not failed_sites - {site}:
                    omitted[site] += 1
            positive_ok = all(s["kind"] != "positive" for s,_ in fails)
            if positive_ok:
                pos_count += 1
                for s,_ in fails:
                    hits[s["id"]] += 1
            status = "allowed" if not fails else ("negative" if positive_ok else "positive")
            table.writerow((*model,status," | ".join(f"{s['id']}: {msg}" for s,msg in fails)))
    endpoints = []
    for s in pos:
        for label,t,err,raw_utc in zip(("ingress","egress"),s["obs"],s["err"],s["raw"]):
            endpoints.append(dict(station=s["id"],contact=label,reported_utc=raw_utc,clock_add_s=s["shift"],
                                  corrected_utc=(epoch+timedelta(seconds=t)).isoformat().replace("+00:00","Z"),
                                  fg_km=point(s,t), early_fg_km=point(s,t-err),late_fg_km=point(s,t+err)))
    summary = dict(event=raw["event"],epoch_utc=raw["epoch_utc"],count=total,positive_compatible=pos_count,
                   allowed=len(survivors),negative_stations={s["id"]:dict(exposures=len(s["frames"]),
                   live_s=sum(b-a for a,b in s["frames"]),detect_s=s["threshold"],clock_add_s=s["shift"]) for s in neg},
                   negative_exclusions={k:dict(count=n,denominator=pos_count,
                      fraction=n/pos_count if pos_count else None) for k,n in hits.items()},
                   bounds={k:[min(x[i] for x in survivors),max(x[i] for x in survivors)] for i,k in enumerate(PARAMS)} if survivors else None,
                   leave_one_site_out=omitted,endpoints=endpoints)
    (out/"report.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    enclosure = write_envelope(survivors,out/"envelope.tsv")
    render(stations,survivors,enclosure,raw["event"],out/"chords.svg")
    return summary


def write_envelope(models,path):
    """Return the outer polygon formed by 72 support lines of the entire family."""
    lines=[]
    with path.open("w",encoding="utf-8",newline="") as target:
        table=csv.writer(target,delimiter="\t")
        table.writerow(("normal_angle_deg","outer_support_km"))
        for deg in range(0,360,5):
            if not models:
                break
            theta=math.radians(deg)
            nx,ny=math.cos(theta),math.sin(theta)
            support=max(f*nx+g*ny+math.hypot(a*math.cos(theta-math.radians(rot)),
                       b*math.sin(theta-math.radians(rot))) for f,g,a,b,rot in models)
            lines.append((nx,ny,support))
            table.writerow((deg,support))
    polygon=[]
    for (x,y,h),(u,v,k) in zip(lines,lines[1:]+lines[:1]):
        det=x*v-u*y
        polygon.append(((h*v-k*y)/det,(x*k-u*h)/det))
    return polygon+polygon[:1]


def render(stations,survivors,enclosure,title,path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.collections import LineCollection
    from matplotlib.lines import Line2D
    fig,ax=plt.subplots(figsize=(9,6.7))
    phase=np.linspace(0,2*math.pi,121)
    ux,uy=np.cos(phase),np.sin(phase)
    paths=[]
    stride=max(1,math.ceil(len(survivors)/60))
    for index,(f,g,a,b,angle) in enumerate(survivors):
        co,si=math.cos(math.radians(angle)),math.sin(math.radians(angle))
        dx,dy=math.hypot(a*co,b*si),math.hypot(a*si,b*co)
        ax.update_datalim([(f-dx,g-dy),(f+dx,g+dy)])
        if index % stride:
            continue
        paths.append(np.column_stack((f+a*ux*co-b*uy*si,g+a*ux*si+b*uy*co)))
    if paths:
        # Plot full set for ordinary families; disclose deterministic thinning on large sets.
        ax.add_collection(LineCollection(paths,colors="#a39ba7",linewidths=.7,alpha=.65))

    if enclosure:
        ax.plot(*zip(*enclosure),color="#786181",lw=1.3,ls="--")
    labels={}
    for s in stations:
        if s["kind"] != "positive":
            continue
        start,end=s["obs"]
        x,y=zip(point(s,start),point(s,end))
        ax.plot(x,y,color="#233e64",linewidth=1.7,marker="o",markersize=3)
        labels.setdefault(s["site"],[]).append(point(s,(start+end)/2))
        for t,err in zip(s["obs"],s["err"]):
            x,y=zip(point(s,t-err),point(s,t+err))
            ax.plot(x,y,color="#de773d",linewidth=4,alpha=.85)
    ax.autoscale()
    if ax.has_data():
        cx,cy=sum(ax.get_xlim())/2,sum(ax.get_ylim())/2
        for station in stations:
            if station["kind"]=="negative" and station["frames"]:
                vx,vy=station["v"]
                t=((cx-station["p"][0])*vx+(cy-station["p"][1])*vy)/(vx*vx+vy*vy)
                a,b=min(station["frames"],key=lambda ab:max(ab[0]-t,t-ab[1],0))
                near=point(station,max(a,min(b,t)))
                ax.update_datalim([near])
                labels.setdefault(station["site"],[]).append(near)
        ax.autoscale()
    has_focus = bool(paths) or any(s["kind"]=="positive" for s in stations)
    if has_focus:
        xmin,xmax=ax.get_xlim()
        ymin,ymax=ax.get_ylim()
        pad=max((xmax-xmin)*.10,(ymax-ymin)*.10,2)
        ax.set(xlim=(xmin-pad,xmax+pad),ylim=(ymin-pad,ymax+pad))
    for s in stations:
        if s["kind"] == "negative":
            segments=[[point(s,a),point(s,b)] for a,b in s["frames"]]
            ax.add_collection(LineCollection(segments,colors="#248565",linewidths=3))
    if not has_focus:
        ax.autoscale()
    ax.set_aspect("equal",adjustable="box")
    ax.invert_xaxis()
    ax.set(xlabel="East, f (km)     ←",ylabel="North, g (km)",title=title)
    for site,positions in labels.items():
        xy=np.mean(positions,axis=0)
        label=site if len(positions)==1 else f"{site} ({len(positions)})"
        ax.annotate(label,xy,xytext=(2,4),textcoords="offset points",fontsize=7,
                    bbox=dict(facecolor="white",edgecolor="none",alpha=.7,pad=.4))
    count=len(survivors)
    shown=len(paths)
    ax.grid(alpha=.16)
    ax.legend(handles=[Line2D([],[],color=c,label=l,lw=w) for c,l,w in [
        ("#a39ba7",f"Allowed outlines ({shown} of {count})",1),("#786181","Outer support envelope",1),
        ("#233e64","Positive chord",2),("#de773d","Contact tolerance",4),("#248565","Live negative exposure",3)]],
        loc="upper center",bbox_to_anchor=(.5,-.15),ncol=2,frameon=False)
    fig.subplots_adjust(bottom=.23)
    fig.savefig(path,format="svg",bbox_inches="tight",metadata={"Date":None})
    plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("event",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        raw=json.loads(args.event.read_text(encoding="utf-8"))
        summary=run(raw,args.out)
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as error:
        parser.exit(2,f"invalid event/output: {error}\n")
    print(f"models={summary['count']} positive={summary['positive_compatible']} allowed={summary['allowed']}")
    for site,n in summary["leave_one_site_out"].items():
        print(f"omit {site}: {n}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
