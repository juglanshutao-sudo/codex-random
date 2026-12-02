"""Run the precommitted V0 probe. python probe.py > evidence/v0.json"""
from hashlib import sha256
import json
from growth import MASKS, grow

def main():
    trials, geometries = [], []
    for mask in MASKS:
        record = grow(73, mask, 900, 36000, apron=0)
        repeat = grow(73, mask, 900, 36000, apron=0)
        prior = {tuple(p) for p in record["seeds"]}
        violations = 0
        for x, y, px, py in record["events"]:
            violations += int(not (2 <= x < 148 and 2 <= y < 178 and (x, y) not in prior
                                   and (px, py) in prior and abs(px - x) + abs(py - y) == 1))
            prior.add((x, y))
        geometries.append(prior)
        trial = {k: v for k, v in record.items() if k not in ("seeds", "events")}
        trial.update(violations=violations, identical=record == repeat,
                     history_sha256=sha256(json.dumps(record).encode()).hexdigest())
        assert trial["status"] == "complete" and not violations and trial["identical"]
        trials.append(trial)
    print(json.dumps({"trials": trials, "fault_caldera_jaccard":
                      len(geometries[0] & geometries[1]) / len(geometries[0] | geometries[1])}, indent=2))

if __name__ == "__main__":
    main()
