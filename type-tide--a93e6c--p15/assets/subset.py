"""Rebuild the distribution font from Debian's fonts-noto-cjk."""
import json
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
score = json.loads((ROOT / "score.json").read_text())
text = json.dumps(score, ensure_ascii=False) + "".join(chr(i) for i in range(32, 127))
source = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
font = TTFont(source, fontNumber=2, recalcTimestamp=False)
subsetter = subset.Subsetter()
subsetter.populate(text=text)
subsetter.subset(font)
# Use a distinct family/PostScript name for this modified font.
for record in font["name"].names:
    if record.nameID in {1, 3, 4, 6, 16}:
        record.string = "SaltStudySerif".encode(record.getEncoding())
top = font["CFF "].cff.topDictIndex[0]
top.FullName = top.FamilyName = "SaltStudySerif"
font["CFF "].cff.fontNames[0] = "SaltStudySerif"
font.save(ROOT / "assets/SaltStudySerif.otf")
