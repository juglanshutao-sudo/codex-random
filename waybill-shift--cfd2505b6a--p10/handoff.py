"""Build self-contained shift-end records solely from facts available at handoff."""
import hashlib
import json


def make_receipt(run, layout=None):
    stop = run["route"][run["cursor"]]
    facts = dict(shift=run["no"], station=stop, route=run["route"], operations=run["receipts"],
                 source="snapshot" if layout is not None else "legacy")
    if layout is not None:
        facts.update(line=layout["name"], train=layout["train"])
        cars = []
        for car in layout["cars"]:
            target, cargo, _ = car["bills"][car["face"] - 1]
            track = car["track"]
            station = layout["tracks"][track]["station"] if track is not None else stop
            cars.append(dict(id=car["id"], track=track, station=station, face=car["face"],
                             target=target, cargo=cargo, length=car["length"], ready=car["ready"]))
        facts["cars"] = cars
        aboard = [car for car in cars if car["track"] is None]
        facts["consist"] = dict(count=len(aboard), length=sum(car["length"] for car in aboard))
    else:
        # V1/V2 archives recorded moves, not the entire roster or its configuration.
        # The last actual move fixes position and, under the recorded close rule,
        # the post-close face. A planned but unconfirmed job proves neither.
        touched = {}
        for cursor, op, cid, track, cargo, face in run["receipts"]:
            drop = op == "drop"
            touched[cid] = dict(id=cid, track=track if drop else None,
                                station=run["route"][cursor] if drop else stop,
                                face=face % 4 + 1 if drop else face)
        facts["cars"] = list(touched.values())
    encoded = json.dumps(facts, sort_keys=True, ensure_ascii=False, separators=(",",":")).encode()
    facts["number"] = f'HJ-{run["no"]:04d}-{hashlib.sha256(encoded).hexdigest()[:12].upper()}'
    return facts
