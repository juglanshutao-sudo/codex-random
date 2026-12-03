"""Reproduce V2 ablation from the nine-person edition without the game engine."""
import json
from oracle import DATA,tables

rows=[row for row in DATA["chapters"][-1]["family"] if row[0]!="归沚"]
words=tables(rows)
def possible(omit=None):
    return [name for name,_,_ in rows if all(b for i,b in enumerate([
        words["layer"].get(("迁灯",name))=="aru",
        any(words["personal"].get((w,name))=="nov" for w in ["絮平","织苇"]),
        words["house"].get(("淡桥",name))=="var"
    ]) if i!=omit)]
result={"all":possible(),"omit_each":[possible(i) for i in range(3)]}
assert result["all"]==["汀乙"] and [len(r) for r in result["omit_each"]]==[3,2,2]
print(json.dumps(result,ensure_ascii=False,indent=2))
