"""Independent acceptance assertions for the two public puzzles and their minute model."""
import copy
from datetime import datetime
from rail import MIN, clock_at, inverse, load, parse, show, solve

line=load()
day,night=line["cases"]
count=0


def check(name,yes):
    global count
    assert yes,name
    count += 1
    print(f"{count:02} PASS {name}")


def obs(clock,stamp,station="A",error=0):
    return dict(clock=clock,station=station,stamp=stamp,error=error)


def routes(network,puzzle):
    return {tuple(r["pair"]):r for r in solve(network,puzzle)["routes"]}


def expect_error(f,phrase):
    try:
        f()
    except ValueError as exc:
        return phrase in str(exc)
    return False


same=copy.deepcopy(line)
same['stations']['A']['lon']=0
check("same meridian mean equals railway",inverse(same,obs("mean","1897-09-23 12:00"))==[parse("1897-09-23 12:00")])
sameread=[inverse(line,obs("mean","1897-09-23 12:00",s))[0] for s in "ABC"]
check("same local dial at distinct railway instants",[m.strftime("%H:%M") for m in sameread]==["12:08","11:58","11:54"])
sametrain=[clock_at(line,s,"mean",parse("1897-09-23 12:00")) for s in "ABC"]
check("same instant shows three local dials",[m.strftime("%H:%M") for m in sametrain]==["11:52","12:02","12:06"])
all_day=routes(line,day)
all_night=routes(line,night)
check("18 pairs exhausted",len(all_day)==len(all_night)==9)
check("exact transfer accepted",all_day["L13","R22"]["margins"]["换乘"]==[0,0] and all_day["L13","R22"]["grade"]=="稳妥")
check("one minute short rejected",all_day["L13","R20"]["margins"]["换乘"]==[-1,-1] and all_day["L13","R20"]["grade"]=="不可行")
ready=inverse(line,night["clues"]["ready"])[0]
check("walk spans midnight",show(ready+4*MIN)=="1897-09-24 00:02")
check("witness window inclusive",all_night["N5","M21"]["success"]==2 and all_night["N5","M21"]["worlds"]==3)
check("unique robust tickets",[k for k,v in all_day.items() if v["grade"]=="稳妥"]==[("L13","R22")] and [k for k,v in all_night.items() if v["grade"]=="稳妥"]==[("N5","M23")])
wrong=copy.deepcopy(line)
wrong["equation"]["1897-09-24"]=7
check("using previous-day equation changes verdict",routes(wrong,night)["N5","M23"]["grade"]=="有条件")
missing=dict(line,reference_longitude=None)
check("missing railway reference stops certification",expect_error(lambda:solve(missing,night),"证据不足"))
check("local mean date chooses earlier equation when railway has crossed midnight",
      show(clock_at(line,"A","sun",parse("1897-09-24 00:03")))=="1897-09-24 00:02")
check("apparent date differs from local mean date in inverse",
      list(map(show,inverse(line,obs("sun","1897-09-24 00:02"))))==["1897-09-24 00:03"])
check("forward jump at midnight leaves missing displayed minute",
      expect_error(lambda:inverse(line,obs("sun","1897-09-24 00:07")),"没有可用"))
overlap=copy.deepcopy(line)
overlap["equation"]["1897-09-24"]=6
check("backward jump preserves both inverse readings",
      list(map(show,inverse(overlap,obs("sun","1897-09-24 00:06"))))==["1897-09-24 00:07","1897-09-24 00:08"])
origin=parse("1897-09-23 01:00")
trials=0
for i in range(46*60):
    moment=origin+i*MIN
    for s in "ABC":
        for kind in ("rail","mean","sun"):
            reading=clock_at(line,s,kind,moment)
            assert moment in inverse(line,obs(kind,show(reading),s))
            trials+=1
check(f"{trials:,} forward/inverse memberships, all minutes over 46 h",True)
