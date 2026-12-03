"""First constraint spike. Run from the project root."""
from pathlib import Path
import re

path = Path(__file__).with_name("u-draft.txt")
for n, line in enumerate(path.read_text().splitlines(), 1):
    bad = [w for w in re.findall("[A-Za-z']+", line) if set(w.lower()) & set("aeioy")]
    print(f"{n:02d} {'REVISE ' + ', '.join(bad) if bad else 'OK'} | {line}")
