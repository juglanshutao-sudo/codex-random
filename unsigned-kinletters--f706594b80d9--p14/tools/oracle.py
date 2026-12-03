"""Independent extensional finite model. Uses tuple addresses, no runtime imports."""
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "atlas.json").read_text(encoding="utf-8"))
OPTIONS = (("birth", "layer"), ("personal", "branch"), ("range", "house"))


def tables(rows):
    # Each path is a list of descendants starting just below the root.
    codes, years = {}, {}
    for name, year, parent in rows:
        codes[name] = () if parent is None else codes[parent] + (name,)
        years[name] = year
    out = {r: {} for group in OPTIONS for r in group}
    for src, dst in itertools.permutations(codes, 2):
        a, b = codes[src], codes[dst]
        different = len(a) != len(b)
        direct = a == b[:len(a)] or b == a[:len(b)]
        same_parent = not different and a[:-1] == b[:-1]
        common = sum(1 for _ in itertools.takewhile(lambda x:x[0]==x[1], zip(a,b)))
        steps = len(a) + len(b) - 2*common
        age = years[dst] < years[src]
        by_house = age if different or same_parent else years[b[-2]] < years[a[-2]]
        pair = src, dst
        out["birth"][pair] = ("aru" if age else "edo") if different else None
        out["layer"][pair] = ("aru" if len(b)<len(a) else "edo") if different else None
        out["personal"][pair] = None if different else ("sai" if age else "nov")
        out["branch"][pair] = None if different else ("sai" if by_house else "nov")
        out["range"][pair] = "li" if steps<=3 else "var"
        out["house"][pair] = "li" if direct or same_parent else "var"
    return out


def models(clues, options, table):
    return [r for r in options if all(table[r].get((w,t))==term for w,t,term,*_ in clues)]


def recipients(rows, clues, axes, table):
    return [name for name,_,_ in rows
            if all(table[axes[f]].get((w,name))==token for w,f,token,_ in clues)]


def evaluate():
    train = tables(DATA["training"])
    settled, report = [], []
    for idx, chapter in enumerate(DATA["chapters"]):
        start, qs = chapter["letters"], chapter["queries"]
        opts = OPTIONS[idx]
        assert set(opts)=={o[0] for o in chapter["options"]}
        assert len(models(start,opts,train))==2
        true, = models(start+qs,opts,train)
        table = tables(chapter["family"])
        assert set(row[0] for row in chapter["family"]).isdisjoint(row[0] for row in DATA["training"])
        assert len({row[0] for row in chapter["family"]})==len(chapter["family"])
        checks,keys = [],[]
        for n in range(4):
            for subset in itertools.combinations(range(len(qs)),n):
                left=models(start+[qs[i] for i in subset],opts,train)
                assert true in left
                destinations=sorted({p for opt in left for p in recipients(chapter["family"],chapter["fragments"],settled+[opt],table)})
                checks.append(dict(asked=[i+1 for i in subset],models=left,recipients=destinations))
                if n==1 and len(left)==1:keys.append(subset[0])
        assert len(keys)==1
        rem=models(start+[q for i,q in enumerate(qs) if i!=keys[0]],opts,train)
        assert len(rem)==2
        assert len(checks[0]["recipients"])>1
        result,=recipients(chapter["family"],chapter["fragments"],settled+[true],table)
        one=[z for z in checks if len(z["asked"])==1]
        two=[z for z in checks if len(z["asked"])==2]
        report.append(dict(chapter=idx+1, surviving=true, destination=result, critical_query=keys[0]+1,
                           removed_critical_card=rem, subsets=checks,
                           single_random=f"{sum(len(x['models'])==1 for x in one)}/{len(one)}",
                           two_random=f"{sum(len(x['models'])==1 for x in two)}/{len(two)}",
                           informed_first="1/1"))
        settled.append(true)
    return report


if __name__=="__main__":
    print(json.dumps(evaluate(),ensure_ascii=False,indent=2))
