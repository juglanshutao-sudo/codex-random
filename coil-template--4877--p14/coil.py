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


def measurement(value, field, low, high):
    if not re.fullmatch(r"(?:[0-9]{1,4}(?:\.[0-9]{1,3})?|\.[0-9]{1,3})", value):
        raise ValueError(f"{field}: enter millimetres with up to 3 decimal places")
    n = Decimal(value)
    if not Decimal(str(low)) <= n <= Decimal(str(high)):
        raise ValueError(f"{field}: expected {low} to {high} mm")
    return float(n)


@dataclass(frozen=True)
class Row:
    index: int
    name: str
    qty: int
    coil: Coil
    angle: float
    radius: float

    @property
    def total(self):
        return self.coil.length*self.qty

    @property
    def height(self):
        return 42 if self.radius <= 15 else 51+2*self.radius

    def walk(self):
        whole, rest = divmod(round(self.coil.length*1000),150000)
        if not whole:
            return f"Mark at {fmt(rest/1000)} mm"
        return f"{whole} x 150 mm" + (f" + {fmt(rest/1000)} mm" if rest else "")


def read_rows(src):
    with Path(src).open(encoding="utf-8-sig",newline="") as f:
        inp=csv.DictReader(f,strict=True)
        if inp.fieldnames != FIELDS:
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
                rows.append(Row(num,name,int(raw),c,theta,c.envelope(theta)))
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
            writer.writerow(FIELDS+["turns","gauge_diameter_mm","subtotal_mm","ruler_marks"])
            for r in rows:
                writer.writerow([r.name,fmt(r.coil.length),fmt(r.coil.thickness),fmt(r.coil.mandrel),r.qty,
                                 f"{r.angle/math.tau:.6f}",f"{2*r.radius:.4f}",fmt(r.total),r.walk()])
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
