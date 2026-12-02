"""Standalone V0 experiment: scalar fallback tears the decomposed accent."""
import json
import subprocess
from pathlib import Path
from fontTools.ttLib import TTFont

base = Path(__file__).resolve().parents[1]
sequence = 'e\u0301👩\u200d🔬♥\ufe0f'
split = subprocess.check_output(['node', '-e', '''
const s=new Intl.Segmenter("und",{granularity:"grapheme"});
console.log(JSON.stringify(Array.from(s.segment(process.argv[1]), x=>x.segment)));
''', sequence], text=True)
clusters = json.loads(split)
pairs = []
for label in ['Dispatch', 'Archive', 'Signals']:
    with TTFont(base / 'examples/fonts' / (label + '.ttf')) as face:
        cmap = face.getBestCmap()
        pairs.append((label, set(cmap)))
        if label == 'Signals':
            uvs = any((0x2665, None) in t.uvsDict.get(0xfe0f, []) for t in face['cmap'].tables if t.format == 14)
def first(chars):
    return next((name for name, cmap in pairs if all(ord(c) in cmap for c in chars)), None)
result = dict(text=sequence, segments=clusters, scalar_first=[first(c) for c in sequence[:2]],
              whole_first=first(clusters[0]), signals_explicit_heart_emoji_variation=uvs,
              signals_contains_zwj_components=all(ord(c) in pairs[-1][1] for c in '👩🔬'))
assert clusters == ['e\u0301','👩\u200d🔬','♥\ufe0f'] and result['whole_first']=='Archive' and uvs
print(json.dumps(result, ensure_ascii=False, indent=2))
