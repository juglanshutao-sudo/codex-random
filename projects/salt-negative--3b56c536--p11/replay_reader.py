"""Assemble a portable offline reader with its actual validated archives."""
import json
from pathlib import Path
from printmaker import GROUNDS, SCORES

ASSETS = Path(__file__).resolve().parent / "reader"


def render(records, score):
    payload = {"records": records, "inks": SCORES[score], "grounds": GROUNDS}
    template = (ASSETS/"frame.html").read_text()
    return (template.replace("__STYLE__", (ASSETS/"style.css").read_text())
            .replace("__SCRIPT__", (ASSETS/"reader.js").read_text())
            .replace("__DATA__", json.dumps(payload,separators=(",",":")).replace("<",r"\u003c")))
