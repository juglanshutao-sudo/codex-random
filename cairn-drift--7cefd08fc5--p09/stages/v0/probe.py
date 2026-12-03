"""Small independent graph prototype. Run: python stages/v0/probe.py"""
import json

BOARD = {"C3":"W", "C2":"B", "B2":"BW", "B4":"BWB", "A5":"W",
         "D3":"B", "E3":"A", "E2":"AW", "D4":"W"}
DIRS = ((1,0),(1,-1),(0,-1),(-1,0),(-1,1),(0,1))

def walk(k, step, distance=1):
    return chr(ord(k[0])+step[0]*distance)+str(int(k[1])+step[1]*distance)

def jump(board, source, target):
    assert board[source][-1] == "W"
    assert not all(walk(source,d) in board for d in DIRS)
    assert target in board and target in [walk(source,d,len(board[source])) for d in DIRS]
    merged = board.copy()
    merged[target] += merged.pop(source)
    # Iteratively grow the *set* of anchored coordinates to a fixed point.
    alive = {k for k,v in merged.items() if "A" in v}
    while True:
        grown = alive | {k for k in merged if any(walk(k,d) in alive for d in DIRS)}
        if grown == alive:
            break
        alive = grown
    return {k:v for k,v in merged.items() if k in alive}, sorted(merged.keys()-alive)

if __name__ == "__main__":
    survivors, lost = jump(BOARD,"C3","D3")
    assert survivors == {"D3":"BW","E3":"A","E2":"AW","D4":"W"}
    assert lost == ["A5","B2","B4","C2"]
    print(json.dumps({"jump":["C3","D3"],"surviving_bottom_to_top":survivors,"lost":lost},indent=2))
