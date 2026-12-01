"""Independent PDF page-box and content checks, plus first-page proof images."""
from pathlib import Path
import fitz
root=Path(__file__).resolve().parent.parent
for directory in sorted((root/'examples').iterdir()):
    file=directory/'templates.pdf'
    with fitz.open(file) as document:
        assert len(document)==len(list(directory.glob('cut-*.svg')))
        for page in document:
            w,h=page.rect.width*25.4/72,page.rect.height*25.4/72
            assert abs(w-210)<.02 and abs(h-297)<.02 and len(page.get_drawings())>=3
            pix=page.get_pixmap()
            assert min(pix.samples)<90
        document[0].get_pixmap().save(root/'evidence'/(directory.name+'-sheet.png'))
        print(f'{directory.name}: {len(document)} vector PDF pages, {w:.3f} x {h:.3f} mm; each page rasterised')
