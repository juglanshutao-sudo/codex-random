"""Regenerate small OFL test faces from the Debian Noto packages (optional)."""
from pathlib import Path
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = Path('/usr/share/fonts/truetype/noto')
LATIN = ''.join(chr(i) for i in range(32, 127)) + '·'
FACES = [
    ('Dispatch', 'NotoSans-Regular', LATIN),
    ('Archive', 'NotoSans-Regular', LATIN + '\u0301ΑίθουσαΒ→'),
    ('NaskhDesk', 'NotoSansArabic-Regular', ' القاعةب'),
    ('Signals', 'NotoColorEmoji', '👩🔬\u200d♥❤\ufe0f🇯🇵👍🏽'),
]

def main():
    for label, original, keep in FACES:
        face = TTFont(SYSTEM / (original + '.ttf'), recalcTimestamp=False)
        options = subset.Options()
        options.name_IDs = ['*']
        options.name_languages = ['*']
        selection = subset.Subsetter(options=options)
        selection.populate(text=keep)
        selection.subset(face)
        names = face['name']
        replacements = {1: label, 2: 'Regular', 3: 'GlyphRelay-' + label + '-1',
                        4: label + ' Regular', 6: label + '-Regular', 16: label, 17: 'Regular'}
        for record in list(names.names):
            if record.nameID in replacements:
                names.setName(replacements[record.nameID], record.nameID, record.platformID,
                              record.platEncID, record.langID)
        face.save(ROOT / 'examples/fonts' / (label + '.ttf'))
        face.close()

if __name__ == '__main__':
    main()
