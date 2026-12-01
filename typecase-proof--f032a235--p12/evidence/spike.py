"""V0: reproduce the first positive and negative controls on the bundled face."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import Engine

hb = Engine()
with hb.open((ROOT / "assets/DejaVuSerif.ttf").read_bytes()) as (font, upem):
    print(f"HarfBuzz {hb.version}; units/em {upem}")
    for word in ("AV", "HH"):
        a, b = (hb.run(font, word, "en", {"kern": k}) for k in (0, 1))
        print(word, json.dumps({"off": a, "on": b}, sort_keys=True))
        assert (a["glyphs"][1]["origin"] == b["glyphs"][1]["origin"]) == (word == "HH")
