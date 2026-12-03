"""Counterfactual comparison from the author's saved and verified draft."""
from copy import deepcopy

from braid import DraftError,check,compose,plans,require,validate,witness


def moves(old,new):
    return [i+1 for i,rid in enumerate(old) if rid!=new[i]]


def ids(d,solution):
    return [solution[i] for i in range(len(d["head"]))]


def rehearse(d,row,rid,pick,limit=8):
    """Return (report, chosen draft), or (infeasibility report, None)."""
    validate(d)
    require(all(d["chosen"]),"先用 solve 保存一版完整底稿，再试排")
    try:
        check(d,dict(enumerate(d["chosen"])))
    except DraftError:
        raise DraftError("底稿的已选行尚未通过当前约束，请先 solve，再试排")
    require(1<=row<=len(d["head"]),"试排行号超出范围")
    require(1<=pick<=limit,f"方案号须在 1 至 {limit} 内")
    target=str(row)
    require(target not in d["locks"] or d["locks"][target]==rid,"目标行已锁，请先 unpin 或另存底稿")
    trial=deepcopy(d)
    trial["locks"][target]=rid
    validate(trial)
    results=list(plans(trial,take=limit+1))
    if not results:
        return witness(trial),None
    require(pick<=len(results),f"此次只有 {len(results)} 个最少改动方案")
    options=[dict(choice=i+1,ids=ids(d,s),changed=moves(d["chosen"],s)) for i,s in enumerate(results[:limit])]
    by_id={r["id"]:r for r in d["bank"]}
    for option in options:
        option["readings"]=[dict(row=i,previous=d["chosen"][i-1],id=option["ids"][i-1],
                                 text=by_id[option["ids"][i-1]]["text"]) for i in option["changed"]]
    selected=results[pick-1]
    minimum=len(moves(d["chosen"],selected))
    displaced=[]
    for i in moves(d["chosen"],selected):
        if i==row:
            continue
        old=d["chosen"][i-1]
        counter=deepcopy(trial)
        counter["locks"][str(i)]=old
        restored=compose(counter)
        item=dict(row=i,previous=old,selected=selected[i-1])
        if restored is None:
            item.update(keeping="impossible",certificate=witness(counter))
        else:
            changes=moves(d["chosen"],restored)
            item.update(keeping="equal-cost" if len(changes)==minimum else "higher-cost",
                        changes_if_kept=changes,counterexample=ids(d,restored))
        displaced.append(item)
    report=dict(format="shuang-an/rehearsal-1",title=d["title"],head=d["head"],tail=d["tail"],
                requested=dict(row=row,id=rid),previous=d["chosen"],minimum_changes=minimum,
                unique=len(results)==1,more_than_listed=len(results)>limit,choices=options,
                selected=pick,displacements=displaced)
    trial["chosen"]=ids(d,selected)
    return report,trial
