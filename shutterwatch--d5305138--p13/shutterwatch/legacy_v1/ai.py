"""Local guard memory; no player/session reference crosses the decision API."""
from __future__ import annotations
from dataclasses import dataclass,field
from .perception import DIRS,distance

@dataclass
class Observation:
    seen:tuple[int,int]|None=None
    visibility:int=0
    noises:list[dict]=field(default_factory=list)
    reports:list[dict]=field(default_factory=list)

def make_guard(ident,pos,facing,patrol,seed=0,pace=2):
    return {"id":ident,"pos":list(pos),"facing":facing,
        "patrol":[list(p) for p in patrol],"patrol_index":0,"mode":"patrol",
        "suspicion":0,"target":None,"evidence":"none","evidence_tick":-999,
        "search_until":0,"next_move":2+seed%2,"pace":pace,"report_after":0,
        "search_index":seed%4,"seen_ticks":0,"door_wait":0,"report_count":0}

def decide(guard,observation,navigation,tick):
    """Return a terrain step and optional dated report, mutating only this guard."""
    report=None;fresh=False
    if observation.seen is not None:
        guard["target"]=list(observation.seen);guard["evidence"]="sight";guard["evidence_tick"]=tick
        guard["suspicion"]=min(100,guard["suspicion"]+observation.visibility)
        guard["seen_ticks"]+=1;guard["mode"]="chase" if guard["suspicion"]>=100 else "suspicious";fresh=True
    else:
        guard["seen_ticks"]=0
        if guard["mode"]=="chase":guard["mode"]="investigate"
        if observation.noises and not (guard["evidence"]=="sight" and tick-guard["evidence_tick"]<3):
            noise=max(observation.noises,key=lambda n:(n["energy"],n["pos"][1],n["pos"][0]))
            guard["target"]=list(noise["pos"]);guard["evidence"]=noise.get("kind","sound");guard["evidence_tick"]=tick
            guard["suspicion"]=min(79,max(guard["suspicion"],24+3*noise["energy"]))
            guard["mode"]="investigate";fresh=True
        if observation.reports and not fresh:
            latest=max(observation.reports,key=lambda r:r["evidence_tick"])
            if latest["evidence_tick"]>guard["evidence_tick"] and tick-latest["evidence_tick"]<=12:
                guard["target"]=list(latest["target"]);guard["evidence"]="report:"+latest["from"]
                guard["evidence_tick"]=latest["evidence_tick"]
                guard["suspicion"]=min(79,max(guard["suspicion"],40));guard["mode"]="investigate";fresh=True
        if not fresh:guard["suspicion"]=max(0,guard["suspicion"]-3)
    if fresh and guard["suspicion"]>=45 and tick>=guard["report_after"] and not guard["evidence"].startswith("report:"):
        report={"from":guard["id"],"target":list(guard["target"]),"evidence_tick":guard["evidence_tick"],"deliver":tick+2}
        guard["report_after"]=tick+12;guard["report_count"]+=1
    target=guard["target"]
    if guard["mode"] in ("suspicious","investigate") and target and list(guard["pos"])==list(target) and not fresh:
        guard["mode"]="search";guard["search_until"]=tick+8
    if guard["mode"]=="search":
        if tick>=guard["search_until"]:guard["mode"]="return";guard["target"]=None
        elif tick>=guard["next_move"]:
            guard["facing"]=list(DIRS)[guard["search_index"]%4];guard["search_index"]+=1;guard["next_move"]=tick+guard["pace"]
        return None,report
    if guard["mode"] in ("suspicious","investigate") and tick-guard["evidence_tick"]>16:
        guard["mode"]="return";guard["target"]=None
    if guard["mode"] in ("patrol","return"):
        route=guard["patrol"]
        if guard["mode"]=="return":guard["patrol_index"]=min(range(len(route)),key=lambda i:distance(guard["pos"],route[i]))
        target=route[guard["patrol_index"]]
        if list(guard["pos"])==target:
            guard["mode"]="patrol";guard["patrol_index"]=(guard["patrol_index"]+1)%len(route);target=route[guard["patrol_index"]]
    else:target=guard["target"]
    if tick<guard["next_move"] or target is None:return None,report
    guard["next_move"]=tick+guard["pace"];step=navigation(tuple(guard["pos"]),tuple(target))
    if step:
        delta=(step[0]-guard["pos"][0],step[1]-guard["pos"][1])
        guard["facing"]=next((n for n,d in DIRS.items() if d==delta),guard["facing"])
    return step,report
