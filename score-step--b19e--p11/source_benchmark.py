"""Reproduce an external, voice-projected (n)ASAP comparison with a frozen model."""
import argparse
import hashlib
import json
import re
import urllib.request
from pathlib import Path
from alignment import BASELINE, decode, parameters, steps
from score_step import HERE, evaluate, read

BASE = ("https://raw.githubusercontent.com/pymatchmaker/matchmaker-benchmark-data/"
        "07f176614f2b00a3373e772ba684ba896ff44a41/asap/match/")
FILES = {
    "Bach_Fugue_bwv_858_VuV01M.match":"4ea41e45624197d60d85fd8045d00c65b3ee86e8f154127e8d854de3617d86f0",
    "Bach_Fugue_bwv_862_Song04M.match":"5880c6ce188798606a85452604fde7f17c4d47f9c5c61a49909df42bae92bf00",
    "Bach_Fugue_bwv_863_LeeN01M.match":"26a84add9defaff7d25b9711a138ba35faa5ae5b91dd703a304720f437d7f4fc",
}
SNOTE = re.compile(r"snote\([^,]+,\[([A-G]),([^\]]+)\],(-?\d+),[^,]+,[^,]+,[^,]+,([^,]+),[^,]+,\[v2,staff1[^\]]*\]\)-(.*)\.")
NOTE = re.compile(r"note\([^,]+,(\d+),(\d+),.*\)")


def extract(name, data):
    lines = data.decode("utf8").splitlines()
    def meta(key):
        return int(next(x for x in lines if x.startswith(f"info({key},")).split(",")[1].split(")")[0])
    seconds_per_tick = meta("midiClockRate") / (1e6 * meta("midiClockUnits"))
    score, perf, labels = [], [], []
    for line in lines:
        if "[v2,staff1" not in line:
            continue
        match = SNOTE.fullmatch(line)
        if not match:
            raise ValueError(f"unrecognized score note in {name}")
        letter, alteration, octave, beat, played = match.groups()
        beat = float(beat)
        if score and beat == score[-1][1]:
            # Stop before the whole chord, including its first member.
            score.pop()
            if labels.pop() == "M":
                perf.pop()
            break
        if len(score) == 24:
            break
        pitch = (int(octave)+1)*12 + dict(zip("CDEFGAB",(0,2,4,5,7,9,11)))[letter]
        pitch += {"n":0, "#":1, "b":-1, "##":2, "x":2, "bb":-2}[alteration]
        score.append([pitch, beat])
        if played == "deletion":
            labels.append("D")
        else:
            p, tick = NOTE.fullmatch(played).groups()
            perf.append([int(p), int(tick)*seconds_per_tick])
            labels.append("M")
    return {"piece":name.rsplit("_",1)[0], "take":name, "score":score,
            "performance":perf, "path":"".join(labels)}


def pairs(path, rec):
    return {(i,j) for op,i,j in steps(path, len(rec["score"]), len(rec["performance"])) if op == "M"}


def compare(rec, model):
    # Confirm the first annotated matched note at or after the eighth score event.
    target = pairs(rec["path"],rec)
    anchor = min(pair for pair in target if pair[0] >= 8)
    systems = {}
    for method,w,anchors in [("fixed",BASELINE,()),("learned",parameters(model),()),
                             ("one_confirmed_pair",parameters(model),(anchor,))]:
        result = decode(rec,w,anchors)
        pred = pairs(result["path"],rec)
        # Remove the supplied pair from every method for the assisted comparison.
        tested, estimated = target-{anchor}, pred-{anchor}
        denom = len(tested)+len(estimated)
        systems[method] = {"path":result["path"], "correct_pairs":len(pred & target),
                           "predicted_pairs":len(pred), "other_pair_f1":2*len(tested & estimated)/denom}
    return {"source":rec["take"], "n_score":len(rec["score"]), "reference_pairs":len(target),
            "reference_path":rec["path"], "confirmed_pair":anchor, "systems":systems}


def run(folder, fetch):
    model = read(HERE/"examples/model.json")
    records = []
    for name, digest in FILES.items():
        path = folder/name
        if fetch and not path.exists():
            folder.mkdir(parents=True,exist_ok=True)
            with urllib.request.urlopen(BASE+name,timeout=30) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError(f"download hash mismatch for {name}")
            with path.open("xb") as output:
                output.write(data)
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"source hash mismatch for {name}")
        records.append(extract(name,data))
    # Also enforces the saved model's piece-name and score-shape isolation checks.
    evaluation = evaluate(records,model)
    return {"source_revision":BASE, "source_sha256":FILES, "automatic":evaluation["summary"],
            "excerpts":[compare(rec, model) for rec in records]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path,help="directory containing the three pinned .match files")
    ap.add_argument("--fetch",action="store_true",help="download missing source files into that directory")
    args = ap.parse_args()
    print(json.dumps(run(args.folder,args.fetch),indent=2))
