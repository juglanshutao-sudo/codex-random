"""Independent one-player oracle, enumerating simple cycles and their reachability."""
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0,str(Path.cwd()))
from arena import parse_game
from verify import verify
from solver import solve

rng=random.Random(20261107)
graphs=certs=cycles_checked=0
for play in (0,1):
    for trial in range(256):
        ns=list("abcde")[:3+trial%3]
        edges={v:rng.sample(ns,rng.randint(1,len(ns))) for v in ns}
        colors={v:rng.randrange(6) for v in ns}
        graph=parse_game({"vertices":[{"id":v,"owner":play,"priority":colors[v],"edges":edges[v]} for v in ns]})
        def walk(seen):
            v=seen[-1]
            for w in edges[v]:
                if w in seen:
                    yield seen[seen.index(w):]+[w]
                else:
                    yield from walk(seen+[w])
        reachable={v:list(walk([v])) for v in ns}
        won={v:play if any(max(colors[k] for k in c)%2==play for c in cs) else 1-play
             for v,cs in reachable.items()}
        proper=solve(graph)
        assert proper["winner"]==won and verify(graph,proper)["valid"]
        alt={"convention":"max-even","move":{},"winner":dict.fromkeys(ns,1-play)}
        result=verify(graph,alt)
        assert result["valid"]==all(w==1-play for w in won.values())
        if not result["valid"]:
            c=result["cycle"]
            assert c[0]==c[-1] and all(w in edges[v] for v,w in zip(c,c[1:]))
            assert result["peak"]==max(colors[v] for v in c) and result["peak"]%2==play
            cycles_checked+=1
        graphs+=1;certs+=2
print("one-player games",graphs,"certificates",certs,"witness cycles",cycles_checked,"mismatches 0")
