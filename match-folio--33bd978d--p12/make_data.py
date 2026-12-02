"""Generate two invented workshop-register pairs; IDs and row orders differ by ledger."""
import argparse
import csv
from pathlib import Path
import random

FIRST = "Amber Brindle Cinder Copper Drift Ember Fallow Flint Frost Gilded Glass Gull Hazel Indigo Ivory Juniper Kestrel Linden Mallow Ochre Pearl Quill Reed Sable Saffron Thistle Umber Velvet Willow Wren".split()
LAST = "Beacon Bell Branch Cove Cup Dial Feather Finch Gate Key Knot Lamp Leaf Loft Net Needle Oar Orchard Plume Reed Sail Sheaf Shuttle Spool Star Thread Wheel Wing".split()
PLACES = ["Clasp Quay", "Loom Reach", "Bobbin Bank", "Tallow Strand", "Cairn Ward", "Spindle Row", "Mica Steps", "Dove Lock"]
TRADES = ["bookbinding", "lanternmaking", "dyework", "sailmaking", "brushmaking", "weaving", "clockwork", "glasswork"]
FIELDS = ("name", "year", "place", "trade")
HEAD = ("id", *FIELDS, "source")


def write(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def make_split(out, split, seed, common, only):
    rng = random.Random(seed)
    records = []
    for i in range(common + 2 * only):
        name = rng.choice(FIRST) + " " + rng.choice(LAST)
        records.append(dict(name=name, year=str(rng.randint(1800, 1868)),
                            place=rng.choice(PLACES), trade=rng.choice(TRADES)))
    # Two separate workshops have indistinguishable transcriptions on both sides.
    records[1] = records[0].copy()
    # Several rivals share their near neighbour's title and some context.
    for i in range(3, common, 11):
        records[i]["name"] = records[i-1]["name"]
        records[i]["place"] = records[i-1]["place"]
    pair_ids = {}
    tables = {}
    for side, indices in (("L", list(range(common + only))),
                          ("R", list(range(common)) + list(range(common + only, len(records))))):
        ids = rng.sample(range(10000, 99999), len(indices))
        rng.shuffle(indices)
        rows = []
        for line, (i, number) in enumerate(zip(indices, ids), 1):
            rec = records[i].copy()
            if side == "R" and i > 1:
                roll = rng.random()
                if roll < .20:
                    j = rng.randrange(1, len(rec["name"])-1)
                    rec["name"] = rec["name"][:j] + rec["name"][j+1:]
                elif roll < .32:
                    rec["name"] = " ".join(rec["name"].split()[::-1])
                elif roll < .38:
                    rec["name"] = rng.choice(FIRST) + " " + rec["name"].split()[-1]
                if rng.random() < .24:
                    rec["year"] = str(int(rec["year"]) + rng.choice([-2,-1,1,2]))
                if rng.random() < .18:
                    rec["place"] = rng.choice(PLACES)
                if rng.random() < .10:
                    rec["trade"] = rng.choice(TRADES)
                for field in FIELDS:
                    if rng.random() < .075:
                        rec[field] = ""
            code = f"{split[0].upper()}{side}{number}"
            rec.update(id=code, source=f"{split}-{side}/leaf-{1+(line-1)//8:02d}/entry-{1+(line-1)%8}")
            pair_ids[i, side] = code
            rows.append(rec)
        tables[side] = rows
        write(out / f"{split}_{side}.csv", HEAD, rows)
    gold = [(pair_ids[i,"L"], pair_ids[i,"R"]) for i in range(common)]
    if split == "train":
        matches = set(gold)
        negatives = [(a["id"], b["id"]) for a in tables["L"] for b in tables["R"]
                     if (a["id"], b["id"]) not in matches]
        labels = [(l,r,1) for l,r in rng.sample(gold, 70)] + [(l,r,0) for l,r in rng.sample(negatives, 1050)]
        rng.shuffle(labels)
        keys = ("left_id","right_id","match")
        write(out/"labels.csv", keys, [dict(zip(keys,row)) for row in labels])
    else:
        keys = ("left_id","right_id")
        write(out/"gold.csv", keys, [dict(zip(keys,row)) for row in sorted(gold)])


def generate(out):
    out.mkdir(parents=True, exist_ok=True)
    make_split(out, "train", 71219, 96, 19)
    make_split(out, "heldout", 91494, 48, 12)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    generate(p.parse_args().out)
