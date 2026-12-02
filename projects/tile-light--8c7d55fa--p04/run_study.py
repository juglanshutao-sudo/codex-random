"""Replicate the fixed-grid, fixed-palette mosaic study."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from fixtures import BLOCKS, PALETTES, fixtures
from mosaic import direct_minimum, measure, reconstruct
from probes import scale_rows


def save_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


METRICS = ["tile_y_mae", "linear_rgb_mse", "resolved_de76_rms", "seam_gradient_mae"]


def paired_counts(rows):
    # Conditions are never matched across grids, datasets or palettes.
    groups = {}
    for row in rows:
        key = (row["family"],row["fixture"],row["block"],row["palette"])
        groups.setdefault(key,{})[(row["average"],row["match"])] = row
    counts = {}
    for (family,_,_,palette), methods in groups.items():
        comparisons = [("free average",("code","free"),("linear","free"))] if palette=="free" else [
            ("both stages",("code","code"),("linear","linear")),
            ("average; code match",("code","code"),("linear","code")),
            ("average; linear match",("code","linear"),("linear","linear")),
            ("match; code average",("code","code"),("code","linear")),
            ("match; linear average",("linear","code"),("linear","linear")),
        ]
        for label,baseline,changed in comparisons:
            for metric in METRICS:
                delta = methods[changed][metric] - methods[baseline][metric]
                key = (family,label,metric)
                counter = counts.setdefault(key, [0,0,0])
                index = 0 if delta < -1e-10 else (2 if delta > 1e-10 else 1)
                counter[index] += 1
    return [dict(family=key[0],change=key[1],metric=key[2],lower=a,tied=b,higher=c)
            for key,(a,b,c) in sorted(counts.items())]


def run(out):
    out.mkdir(parents=True,exist_ok=True)
    rows, inputs = [], {}
    for block in BLOCKS:
        for name,family,image in fixtures(block):
            source = image.astype(float)/255
            inputs[f"{block}/{name}"] = hashlib.sha256(image.tobytes()).hexdigest()
            for palette_name,colors in {"free":None, **PALETTES}.items():
                palette = None if colors is None else colors.astype(float)/255
                oracle = None if palette is None else direct_minimum(source,palette,block)
                matches = ["free"] if palette is None else ["code","linear"]
                for average in ["code","linear"]:
                    for match in matches:
                        result = reconstruct(source,block,average,match,palette)
                        scores = measure(source,result,block)
                        gap = None if oracle is None else scores["linear_rgb_mse"] - oracle
                        if gap is not None and gap < -1e-12:
                            raise AssertionError("result below exhaustive lower bound")
                        if average==match=="linear" and abs(gap)>1e-12:
                            raise AssertionError("linear pipeline missed exhaustive optimum")
                        rows.append(dict(fixture=name,family=family,block=block,palette=palette_name,
                                         average=average,match=match,**scores,
                                         direct_minimum_rgb_mse=oracle,excess_rgb_mse=gap))
    save_csv(out/"conditions.csv",rows)
    save_csv(out/"paired.csv",paired_counts(rows))
    save_csv(out/"scale_probe.csv",scale_rows())
    manifest = dict(data_version=1,shape=[65,93,3],dtype="uint8",seed_algorithm="PCG64",
                    blocks=BLOCKS,palettes={k:v.tolist() for k,v in PALETTES.items()},
                    source_sha256_uint8_c_order=inputs)
    (out/"inputs.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("evidence"),help="output directory")
    parser.add_argument("--no-figure",action="store_true",help="write numeric results only")
    args = parser.parse_args()
    rows = run(args.out)
    if not args.no_figure:
        from figure import draw
        draw(args.out)
    oracle = [abs(r["excess_rgb_mse"]) for r in rows if r["match"]==r["average"]=="linear"]
    print(f"{len(rows)} rows; {len(oracle)} finite-palette conditions; maximum optimum gap {max(oracle):.3g}")


if __name__=="__main__":
    main()
