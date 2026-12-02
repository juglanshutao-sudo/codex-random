"""Offline acceptance including a paper-score oracle independent of engine state."""
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

from archive import load
from game import State, Survey, WELLS, legal, play, scores

ROOT = Path(__file__).resolve().parent

def cli(*args, inputs=None, good=True):
    p = subprocess.run([sys.executable,"-B",str(ROOT/"archive.py"),*map(str,args)],
                       input=inputs, capture_output=True, text=True, cwd=ROOT)
    assert (p.returncode==0)==good, (p.returncode,p.stdout,p.stderr)
    return p.stdout if good else p.stderr

def pencil(survey, moves):
    # Paper rows keep the global strip number; a core crosses out one whole column.
    columns = [[letter] for letter in survey.bases]
    claims = [[], []]
    strip_num = 0
    for turn, move in enumerate(moves):
        if move=="pass":
            continue
        action, start = move.split()
        col = WELLS.index(start)
        if action == "core":
            claims[turn%2].append("".join(columns[col]))
            columns[col]=[]
        else:
            a,b = survey.cards[strip_num]
            columns[col].append(a if action=="lay" else b)
            columns[col+1].append(b if action=="lay" else a)
            strip_num += 1
    totals=[]
    for seat, cores in enumerate(claims):
        total=len(cores)
        for core in cores:
            for left,right in zip(core,core[1:]):
                if seat: left,right=right,left
                lower=survey.cycle.index(left)
                if survey.cycle[(lower+1)%3]==right:
                    total+=(3,2,2)[lower]
        totals.append(total)
    return tuple(totals),tuple("".join(c) for c in columns)

def main():
    for path in sorted((ROOT/"examples").glob("field-*.json")):
        survey,moves,state=load(path)
        assert state.closing==2 and len(moves)<=14
        assert pencil(survey,moves)==(scores(survey,state),state.wells)
        assert cli("replay",path)==(ROOT/"evidence"/("demo.txt" if survey.seed==17 else path.stem+".txt")).read_text()
    tied = 0
    for seed in range(128):
        rng=random.Random(seed)
        survey=Survey.deal(seed)
        state=State.start(survey)
        moves=[]
        while state.closing<2:
            choices=legal(state)
            assert all("core "+w not in choices for w,s in zip(WELLS,state.wells) if not s)
            if state.used<8 and state.permits[state.player]==0:
                assert all(not m.startswith("core ") for m in choices)
            move=rng.choice(choices)
            moves.append(move)
            state=play(survey,state,move)
            assert pencil(survey,moves)==(scores(survey,state),state.wells)
            stored=sum(len(core) for entries in state.archive for _,core in entries)
            assert stored+sum(map(len,state.wells))==5+2*state.used
        assert not legal(state) and state.used==8 and 10<=len(moves)<=14
        a,b=scores(survey,state)
        tied+=a==b
    assert tied>0
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/"round.json"
        example=ROOT/"examples/field-17.json"
        data=json.loads(example.read_text())
        moves=data["moves"]
        log=cli("play","--save",target,inputs="core Z\n"+"\n".join(moves[:3])+"\nquit\n")
        assert "unavailable move" in log and load(target)[1]==moves[:3]
        assert "Blue plays" in cli("play","--solo","--resume",target,inputs="quit\n")
        log=cli("play","--resume",target,"--save",target,inputs="\n".join(moves[3:])+"\n")
        assert "Amber wins (11–8)" in log and load(target)[1]==moves
        cli("replay",target,"--turn","15",good=False)
        data["moves"].append("core A")
        target.write_text(json.dumps(data))
        cli("replay",target,good=False)
        data["moves"]=["core A","core A"]
        target.write_text(json.dumps(data))
        assert "turn 2" in cli("replay",target,good=False)
        sheet=Path(tmp)/"sheet.svg"
        cli("sheet",sheet,"--record",example)
        assert sheet.read_bytes()==(ROOT/"evidence/field-17.svg").read_bytes()
        svg=ElementTree.parse(sheet).getroot()
        assert (svg.get("width"),svg.get("height"))==("210mm","297mm")
    print(f"PASS • 3 complete transcripts, independent per-turn paper scoring on 128 random games ({tied} draws), material conservation, limits and closing")
    print("PASS • solo, hot-seat, invalid moves, atomic save/resume, record rejection, replay and A4 sheet")

if __name__=="__main__":
    main()
