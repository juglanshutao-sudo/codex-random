"""Independently decode Gregorio 6's dump and compare every syllable with the ledger."""
import json
from pathlib import Path
import re
import subprocess
import sys

folder = Path(sys.argv[1])
ledger = json.loads((folder/"underlay.json").read_text())
result = subprocess.run(["gregorio","-W","-F","dump","-S",str(folder/"score.gabc")],
                        check=True,capture_output=True,text=True)
assert not result.stderr.strip(), result.stderr
parts = re.split(r"(?m)^   type\s+0 \(GRE_SYLLABLE\)$", result.stdout)[1:]
expected = []
for half, bar in [("mediant","B_DIVISIO_MINOR"),("termination","B_DIVISIO_FINALIS")]:
    rows = ledger["underlay"][half]
    for i,r in enumerate(rows):
        before = i>0 and r["word"]==rows[i-1]["word"]
        after = i+1<len(rows) and r["word"]==rows[i+1]["word"]
        boundary = ("WORD_MIDDLE" if after else "WORD_END") if before else ("WORD_BEGINNING" if after else "WORD_ONE_SYLLABLE")
        expected.append((r["text"],r["notes"],boundary))
    expected.append(("", "", bar))
actual = []
for p in parts:
    # Gregorio inserts a TeX kerning command before visible punctuation.
    p = re.sub(r"beginning of style\s+ST_PROTRUSION_FACTOR.*?end of style\s+ST_PROTRUSION_FACTOR", "", p, flags=re.S)
    lyric = "".join(re.findall(r"(?m)^     character\s+(.+?)$",p))
    pitches = "".join(re.findall(r"(?m)^         pitch\s+([a-m])$",p))
    bar = re.search(r"(?m)^     bar\s+\d+ \(([^)]+)\)",p)
    boundary = bar.group(1) if bar else re.search(r"(?m)^   position\s+\d+ \(([^)]+)\)",p).group(1)
    actual.append((lyric,pitches,boundary))
assert expected == actual, (expected,actual)
print(f"Gregorio recovered {len(actual)-2} exact syllables, pitches and word positions, plus both bars.")
