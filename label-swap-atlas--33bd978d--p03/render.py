"""Build an offline case explorer that embeds only the data it displays."""
import json
from pathlib import Path


def render(out):
    loads = lambda name: json.loads((out/name).read_text(encoding="utf-8"))
    maps = {m["name"]: m for m in loads("maps.json")}
    rows = {}
    for r in loads("runs.json")["rows"]:
        entry = rows.setdefault(r["name"], {})
        entry[r["order"]] = {k: v["picks"] for k, v in r["methods"].items()}
    raw = json.dumps({"maps": maps, "views": rows}, separators=(",",":"), ensure_ascii=False)
    safe = raw.replace("<", "\\u003c")
    template = Path(__file__).with_name("atlas-template.html").read_text(encoding="utf-8")
    (out/"atlas.html").write_text(template.replace("<!--MAP_DATA-->", safe), encoding="utf-8")
    print(out/"atlas.html")
