"""Build the complete offline release with reproducible zip metadata."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
NAMES = ('index.html','app.js','engine.js','style.css','art/coast.webp','art/mill.webp','art/summit.webp')
if __name__ == '__main__':
    with ZipFile(ROOT / 'north-coast.zip', 'w') as archive:
        for name in NAMES:
            info = ZipInfo(name)
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info,(ROOT / name).read_bytes())
