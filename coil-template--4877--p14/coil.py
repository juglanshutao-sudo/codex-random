"""Build a printable tight-coil worksheet from a UTF-8 CSV cutting list."""
import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal
import math
import os
from pathlib import Path
import re
import shutil
import tempfile

from geometry import Coil
from sheet import fmt, pages_for, pdf

PAPERS = {"A4": (210, 297), "Letter": (215.9, 279.4)}
FIELDS = ["name","length_mm","thickness_mm","core_radius_mm","quantity"]
TRIAL_FIELDS = ["thickness_min_mm","thickness_max_mm"]
TRIAL_RESULTS = ["thin_turns","thin_gauge_diameter_mm","thick_turns","thick_gauge_diameter_mm"]


def measurement(value, field, low, high):
    if not re.fullmatch(r"(?:[0-9]{1,4}(?:\.[0-9]{1,3})?|\.[0-9]{1,3})", value):
        raise ValueError(f"{field}: enter millimetres with up to 3 decimal places")
    n = Decimal(value)
    if not Decimal(str(low)) <= n <= Decimal(str(high)):
        raise ValueError(f"{field}: expected {low} to {high} mm")
    return float(n)


@dataclass(frozen=True)
class StockTrial:
    thickness: float
    turns: float
    diameter: float


def stock_trials(fields, coil):
    raw = [fields.get(key, "").strip() for key in TRIAL_FIELDS]
    if not any(raw):
        return ()
    if not all(raw):
        raise ValueError("stock trial: provide both paper thickness endpoints")
    low, high = [measurement(value, key, .03, 1) for value, key in zip(raw, TRIAL_FIELDS)]
    if not low <= coil.thickness <= high or low == high:
        raise ValueError("stock trial: require distinct endpoints bracketing the nominal paper thickness")
    trials = []
    for t in (low, high):
        candidate = Coil(coil.length, t, coil.mandrel)
        angle = candidate.angle()
        trials.append(StockTrial(t, angle/math.tau, 2*candidate.envelope(angle)))
    return tuple(trials)


@dataclass(frozen=True)
class Row:
    index: int
    name: str
    qty: int
    coil: Coil
    angle: float
    radius: float
    trials: tuple

    @property
    def total(self):
        return self.coil.length*self.qty

    @property
    def height(self):
        return self.base_height + (18 if self.trials else 0)

    @property
    def base_height(self):
        return 47 if self.radius <= 15 else 54+2*self.radius

    def cut_steps(self):
        # Keep start and stop at least 1 mm apart, even for 150.001 mm.
        length_um = round(self.coil.length * 1000)
        advances, final_offset = divmod(length_um - 1000, 150000)
        return advances, (final_offset + 1000) / 1000

    def walk(self):
        advances, stop = self.cut_steps()
        return f"Advance {advances} x 150 mm  /  stop {fmt(stop)} mm" if advances else f"Stop {fmt(stop)} mm"



def read_rows(src):
    with Path(src).open(encoding="utf-8-sig",newline="") as f:
        inp=csv.DictReader(f,strict=True)
        if inp.fieldnames not in (FIELDS, FIELDS+TRIAL_FIELDS):
            raise ValueError(f"expected CSV header {','.join(FIELDS)}")
        rows=[]
        for num,fields in enumerate(inp,1):
            try:
                if num>64:
                    raise ValueError("maximum 64 recipes")
                if None in fields or any(v is None for v in fields.values()):
                    raise ValueError("incomplete or extra fields")
                name=fields["name"].strip()
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 -]{0,15}",name):
                    raise ValueError("name: use 1-16 ASCII letters, numbers, spaces or hyphens")
                raw=fields["quantity"].strip()
                if not re.fullmatch(r"[1-9][0-9]{0,2}",raw):
                    raise ValueError("quantity: integer 1 to 999")
                c=Coil(*(measurement(fields[k].strip(),k,a,b) for k,a,b in
                         [("length_mm",1,2000),("thickness_mm",.03,1),("core_radius_mm",0,50)]))
                theta=c.angle()
                rows.append(Row(num,name,int(raw),c,theta,c.envelope(theta),stock_trials(fields,c)))
            except ValueError as exc:
                raise ValueError(f"CSV line {inp.line_num}: {exc}") from exc
    if not rows:
        raise ValueError("cut list is empty")
    return rows


def build(source, paper, output):
    rows=read_rows(source)
    pages=pages_for(rows,paper,PAPERS[paper])
    output=Path(output)
    if output.exists() or output.is_symlink():
        raise ValueError(f"{output} already exists. Choose a new output directory with --out.")
    output.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".coil-", dir=output.parent))
    try:
        pdf(pages,staging/"worksheet.pdf")
        for index,p in enumerate(pages,1):
            p.svg(staging/f"sheet-{index:02d}.svg")
        with (staging/"cut-list.csv").open("w",encoding="utf-8",newline="") as f:
            writer=csv.writer(f)
            with_trials = any(r.trials for r in rows)
            writer.writerow(FIELDS+["turns","gauge_diameter_mm","subtotal_mm","ruler_marks"]+
                            (TRIAL_FIELDS+TRIAL_RESULTS if with_trials else []))
            for r in rows:
                extra = []
                if with_trials:
                    extra = [""]*6
                    if r.trials:
                        lo,hi = r.trials
                        extra = [fmt(lo.thickness),fmt(hi.thickness),f"{lo.turns:.6f}",f"{lo.diameter:.4f}",
                                 f"{hi.turns:.6f}",f"{hi.diameter:.4f}"]
                writer.writerow([r.name,fmt(r.coil.length),fmt(r.coil.thickness),fmt(r.coil.mandrel),r.qty,
                                 f"{r.angle/math.tau:.6f}",f"{2*r.radius:.4f}",fmt(r.total),r.walk()]+extra)
        os.rename(staging,output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    print(f"{len(pages)} {paper} page(s), {sum(r.qty for r in rows)} strips, {fmt(sum(r.total for r in rows))} mm")
    print(output/"worksheet.pdf")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv",type=Path)
    cli.add_argument("--paper",choices=PAPERS,default="A4")
    cli.add_argument("--out",type=Path,default=Path("coil-output"))
    args=cli.parse_args()
    try:
        build(args.csv,args.paper,args.out)
    except (ValueError,OSError,csv.Error) as err:
        cli.exit(2,f"Input/output error: {err}\n")
