"""Load the shared recipe schema and run its deterministic row search."""
import json
from pathlib import Path

from score import validate_sections
from solver import integer, solve


def load_recipe(path):
    raw = json.loads(Path(path).read_text(encoding="utf8"))
    if not isinstance(raw, dict):
        raise ValueError("recipe must be a JSON object")
    required = {"title","notes","intervals","bpm","sections"}
    missing = required-raw.keys()
    extra = raw.keys()-required-{"group","limit","budget"}
    if missing or extra:
        raise ValueError(f"missing fields {sorted(missing)}; unrecognized fields {sorted(extra)}")
    if not isinstance(raw["title"],str) or not 1 <= len(raw["title"].strip()) <= 200:
        raise ValueError("title must be text of 1..200 characters")
    for name,size in (("notes",12),("intervals",11)):
        data = raw[name]
        if not isinstance(data,list) or len(data)!=size:
            raise ValueError(f"{name} must have {size} entries; use null for free positions")
    validate_sections(raw["sections"])
    integer(raw["bpm"],40,240,"bpm")
    if not isinstance(raw.get("group","full"),str):
        raise ValueError("group must be text")
    return raw


def search(spec):
    notes = {i:v for i,v in enumerate(spec["notes"]) if v is not None}
    steps = {i:v for i,v in enumerate(spec["intervals"]) if v is not None}
    return solve(12,notes,steps,spec.get("group","full"),spec.get("limit",8),spec.get("budget",500000))
