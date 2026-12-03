"""Separate replication from RAA's long source table, using SQLite's GROUP BY."""
import csv
import json
import math
import sqlite3
from pathlib import Path

source = Path(__file__).with_name("raa-source.csv")
db = sqlite3.connect(":memory:")
db.execute("create table obs(origin integer, cal integer, amount real)")
with source.open() as stream:
    db.executemany("insert into obs values (?, ?, ?)", [
        (r["origin"], r["development"], r["values"]) for r in csv.DictReader(stream)
    ])

def paired(as_of):
    return dict(db.execute("""
        select a.cal-a.origin+1, sum(b.amount)/sum(a.amount)
        from obs a join obs b on a.origin=b.origin and b.cal=a.cal+1
        where b.cal<=? group by a.cal-a.origin
        order by a.cal-a.origin
    """, (as_of,)))

factors_1990 = paired(1990)
latest = list(db.execute("select origin,amount from obs where cal=1990"))
total = sum(amount for _, amount in latest)
ultimate = sum(amount * math.prod(factors_1990[k] for k in range(1991-ay,10))
               for ay, amount in latest)
train = paired(1989)
holdouts = list(db.execute("""
    select a.cal-a.origin+1,a.amount,b.amount from obs a join obs b
      on a.origin=b.origin and a.cal+1=b.cal where a.cal=1989
"""))
score = [(start * train[k]-end, start-end)
         for k,start,end in holdouts if k in train]
old_train = train.copy()
db.execute("update obs set amount=amount+123456 where cal=1990")
result = {
    "source_rows": db.execute("select count(*) from obs").fetchone()[0],
    "latest": total, "ultimate": ultimate, "outstanding": ultimate - total,
    "cutoff_1989": {"factors": train, "prior_cohorts_on_diagonal": len(holdouts),
                    "scored":len(score), "mae_chain":sum(abs(e) for e,_ in score)/len(score),
                    "mae_latest":sum(abs(e) for _,e in score)/len(score),
                    "heldout_mutation_delta":123456, "factors_equal_after_mutation":old_train==paired(1989)}
}
assert (total, round(ultimate,2), round(ultimate-total,2)) == (160987, 213122.23, 52135.23)
assert len(score) == 8 and 9 not in train and old_train==paired(1989)
print(json.dumps(result,ensure_ascii=False, indent=2))
