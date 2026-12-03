"""Compare the suffix solver with a left-to-right enumeration of marked positions."""
import csv
from itertools import combinations
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from underlay import InputError, Syllable, read_json, solve


def reference(seq, locks, tone, h):
    intro = len(tone["intonation"]) if h=="mediant" else 0
    prep = len(tone[h]["preparation"])
    blocks = tone[h]["accents"]
    scored = []
    for idx in combinations([i for i,s in enumerate(seq) if s.stress],len(blocks)):
        if idx[0] < intro+prep:
            continue
        roles = ["intonation"]*intro + ["tenor"]*(idx[0]-intro-prep) + ["preparation"]*prep
        for j,anchor in enumerate(idx):
            after = idx[j+1] if j+1<len(idx) else len(seq)
            gap = after-anchor-1
            if gap >= len(blocks[j]):
                break
            roles.extend(["accent"]+["tail"]*gap)
        if len(roles)!=len(seq) or any(roles[i-1]!=lock["role"] for i,lock in locks.items()):
            continue
        scored.append((sum(seq[i].stress for i in idx),tuple(i+1 for i in idx)))
    return sorted(idx for score,idx in scored if score==max(p[0] for p in scored))


def run(out):
    writer = csv.writer(out,lineterminator="\n")
    writer.writerow(["seed","trial","tone","half","stress_0_1_2","lock","oracle","solver","outcome"])
    tones = [read_json(ROOT/"tones"/f) for f in ("river.json","arches.json")]
    for seed in (381,799,1103,1747):
        rng = random.Random(seed)
        for trial in range(250):
            tone = rng.choice(tones)
            h = rng.choice(("mediant","termination"))
            seq = [Syllable("la",i,rng.randrange(3)) for i in range(1,rng.randrange(2,11))]
            locks = {}
            if rng.random()<.4:
                locks[rng.randrange(1,len(seq)+1)] = {"role":rng.choice(("intonation","tenor","preparation","accent","tail"))}
            expected = reference(seq,locks,tone,h)
            try:
                actual = [f.accents for f in solve(seq,locks,tone,h)]
            except InputError:
                actual = []
            writer.writerow([seed,trial,tone["name"],h,"".join(str(s.stress) for s in seq),str(locks),expected,actual,
                             "agree" if actual==expected else "mismatch"])
            assert expected == actual, (seed,trial,expected,actual)
if __name__=="__main__":
    run(sys.stdout)
