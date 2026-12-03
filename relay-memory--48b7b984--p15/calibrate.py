"""Check the preregistered positive field and weight unit change on a user-specified trajectory."""
import argparse
from fractions import Fraction as Q
from pathlib import Path
from relay import Relay, read_case, trace, write_csv

FIELD_SCALE, OFFSET, WEIGHT_SCALE = Q(3,2), Q(-1,3), Q(5,2)


def field(h):
    return FIELD_SCALE*h+OFFSET


def measure(source, out):
    relays, drive, loops = read_case(source)
    mapped = tuple(Relay(r.name,field(r.beta),field(r.alpha),r.weight*WEIGHT_SCALE) for r in relays)
    old_ends, old_events = trace(relays,drive)
    new_ends, new_events = trace(mapped,list(map(field,drive)))
    out.mkdir(parents=True,exist_ok=True)
    for name, first, second in [("events",old_events,new_events),("endpoints",old_ends,new_ends)]:
        rows=[]
        for a,b in zip(first,second,strict=True):
            ok = (a["step"]==b["step"] and b["bits"]==a["bits"] and a.get("flips")==b.get("flips")
                  and Q(b["field"])==field(Q(a["field"])) and Q(b["M"])==WEIGHT_SCALE*Q(a["M"])
                  and Q(b["integral"])==Q(a["integral"])*WEIGHT_SCALE*FIELD_SCALE)
            row=dict(step=a["step"],field=a["field"],mapped_field=b["field"],bits=a["bits"],
                     mapped_bits=b["bits"],M=a["M"],mapped_M=b["M"],integral=a["integral"],mapped_integral=b["integral"])
            if name=="endpoints":
                row.update(baseline=a["baseline"],mapped_baseline=b["baseline"])
                ok = ok and Q(b["baseline"])==WEIGHT_SCALE*Q(a["baseline"])
            else:
                row.update(flips=a["flips"],mapped_flips=b["flips"])
            row["pass"]=int(ok)
            rows.append(row)
        write_csv(out/(name+".csv"),rows)
        if not all(r["pass"] for r in rows):
            raise ValueError(f"{name} calibration failed")
    rows=[]
    for i,j in loops:
        before=Q(old_ends[j]["integral"])-Q(old_ends[i]["integral"])
        after=Q(new_ends[j]["integral"])-Q(new_ends[i]["integral"])
        closed=old_ends[i]["bits"]==old_ends[j]["bits"]
        rows.append(dict(start=i,end=j,state_closed=int(closed),signed_integral=str(before),
                         mapped_signed_integral=str(after),expected=str(before*WEIGHT_SCALE*FIELD_SCALE)))
    if rows:
        write_csv(out/"loop_integrals.csv",rows)
    if any(r["mapped_signed_integral"]!=r["expected"] for r in rows):
        raise ValueError("loop integral calibration failed")
    print(f"Validated {len(old_ends)} endpoints, {len(old_events)} events and {len(rows)} loop intervals.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    try:
        measure(args.input,args.out)
    except (OSError,ValueError,KeyError,ZeroDivisionError) as exc:
        parser.exit(2,f"input/output error: {exc}\n")
