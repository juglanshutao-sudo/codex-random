"""Re-verify delivered tile bytes and coordinate provenance against the source database."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
from geometry import windows
import sqlite3


def verify(source, directory):
    report = json.loads((directory/"summary.json").read_text())
    if report.get("schema") != "tilepier/1" or report.get("mode") != "extract":
        raise ValueError("expected a completed extraction")
    root = directory.resolve()
    plans = {level["z"]: windows(level["z"], report["bbox_wsen"]) for level in report["levels"]}
    if len(plans) != len(report["levels"]):
        raise ValueError("duplicate zoom levels in summary")
    counts, seen, problems = {}, set(), []
    uri = source.resolve(strict=True).as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db, (root/"present.jsonl").open() as rows:
        db.execute("BEGIN")
        for line in rows:
            item = json.loads(line)
            z, x, y = (item[k] for k in ("z","x","y"))
            if z not in plans or not any(w.x0 <= x <= w.x1 and w.y0 <= y <= w.y1 for w in plans[z]):
                problems.append({"tile":[z,x,y], "reason":"address outside recorded extraction plan"})
                continue
            name = Path(item["path"])
            file = (root/name).resolve()
            if not file.is_relative_to(root/"tiles") or list(name.parts[:-1]) != ["tiles",str(z),str(x)] or name.stem != str(y):
                raise ValueError("tile path does not match address")
            key=(z,x,y)
            if key in seen or item["tms_row"] != (1 << z)-1-y:
                raise ValueError("duplicate or inconsistent tile address")
            seen.add(key)
            counts[z] = counts.get(z,0) + 1
            matches = db.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?",
                                 (z,x,item["tms_row"])).fetchmany(2)
            if len(matches) != 1 or not file.is_file():
                problems.append({"tile":key, "reason":"missing file or nonunique source"})
                continue
            raw=file.read_bytes()
            if raw != matches[0][0] or len(raw) != item["bytes"] or hashlib.sha256(raw).hexdigest() != item["sha256"]:
                problems.append({"tile":key, "reason":"bytes, source, or digest differ"})
    for level in report["levels"]:
        if counts.get(level["z"],0) != level["present"]:
            problems.append({"zoom":level["z"], "reason":"manifest count differs"})
    return {"checked":len(seen), "problems":problems}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    try:
        result=verify(args.source,args.directory)
        print(json.dumps(result,indent=2))
    except (OSError,ValueError,KeyError,sqlite3.Error) as error:
        parser.error(str(error))
    raise SystemExit(1 if result["problems"] else 0)
