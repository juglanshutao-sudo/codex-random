"""Core source-to-position feasibility probe. Run beside the bundled OFL Noto Sans."""
from fontTools.ttLib import TTFont
from pathlib import Path
import json

p=Path(__file__).parent/'examples/NotoSans-Regular.ttf'
f=TTFont(p)
sub=f['GPOS'].table.LookupList.Lookup[3].SubTable[0]
record=sub.MarkArray.MarkRecord[sub.MarkCoverage.glyphs.index('acutecomb')]
base=sub.BaseArray.BaseRecord[sub.BaseCoverage.glyphs.index('q')].BaseAnchor[record.Class]
adv=f['hmtx']['q'][0]
expected=[base.XCoordinate-record.MarkAnchor.XCoordinate-adv,base.YCoordinate-record.MarkAnchor.YCoordinate]
assert expected==[-35,0]
print(json.dumps({'font':p.name,'lookup':3,'class':record.Class,'covered':len(sub.BaseCoverage.glyphs),'base':[base.XCoordinate,base.YCoordinate],'mark':[record.MarkAnchor.XCoordinate,record.MarkAnchor.YCoordinate],'advance':adv,'expected_offset':expected},indent=2))
