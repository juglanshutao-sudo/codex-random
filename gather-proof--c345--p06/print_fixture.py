"""Create an annotation preflight target and measure actual paper pixels with Poppler."""
import json
from pathlib import Path
import subprocess
import sys

import pymupdf as pdf
from PIL import Image


ROWS = [('screen', 0, False), ('print', 4, True), ('hidden + print', 6, False),
        ('no view + print', 36, True), ('invisible + print', 5, True),
        ('invisible + no view', 33, False), ('no view + invisible + print', 37, True)]
TOP = 108
STEP = 51


def fixture(path):
    with pdf.open() as doc:
        page = doc.new_page(width=396, height=612)
        page.insert_text((17,35),'Paper visibility',fontsize=22,fontname='hebo')
        page.insert_text((17,60),'PRINT FLAGS',fontsize=9)
        page.insert_text((172,60),'FREE TEXT',fontsize=9)
        page.insert_text((289,60),'WIDGET',fontsize=9)
        for index, (name, flags, _) in enumerate(ROWS):
            y = TOP + index*STEP
            page.insert_text((17,y+13),name,fontsize=10)
            box = pdf.Rect(171,y,265,y+25)
            annot = page.add_freetext_annot(box,'INK',fontsize=12, text_color=(0,0,0))
            annot.set_flags(flags)
            widget = pdf.Widget()
            widget.field_name = f'test{index}'
            widget.field_type = pdf.PDF_WIDGET_TYPE_TEXT
            widget.field_value = 'INK'
            widget.text_fontsize = 12
            widget.rect = pdf.Rect(288,y,369,y+25)
            added = page.add_widget(widget)
            doc.xref_set_key(added.xref, 'F', str(flags))
        # An unrecognized annotation bearing the Invisible flag has no handler.
        y = TOP + len(ROWS)*STEP
        page.insert_text((17,y+13),'custom invisible + print',fontsize=10)
        custom = page.add_freetext_annot((171,y,265,y+25),'INK',fontsize=12)
        doc.xref_set_key(custom.xref,'Subtype','/CustomMark')
        doc.xref_set_key(custom.xref,'F','5')
        doc.save(path, deflate=True, no_new_id=True)


def measure(print_pdf, prefix):
    subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-r','72','-png',
                    str(print_pdf),str(prefix)], check=True, capture_output=True)
    pix = Image.open(prefix.with_suffix('.png')).convert('L')
    assert pix.size == (792,612), pix.size
    readings = []
    for index,(name,flags,prints) in enumerate(ROWS + [('custom invisible + print',5,False)]):
        y = TOP+index*STEP
        kinds = [('FreeText',171,265), ('Widget',288,369)] if index < len(ROWS) else [('CustomMark',171,265)]
        for kind, x0, x1 in kinds:
            patch = pix.crop((396+x0,y,396+x1,y+25))
            dark = sum(patch.histogram()[:175])
            readings.append({'case':name,'subtype':kind,'flags':flags,'should_print':prints,'dark_pixels':dark})
    wrong = [r for r in readings if (r['dark_pixels'] < 12 if r['should_print'] else r['dark_pixels'] != 0)]
    if wrong:
        raise AssertionError(f'Poppler paper pixels differ: {wrong}')
    return readings


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        fixture(Path(sys.argv[2]))
    elif sys.argv[1] == 'read':
        print(json.dumps(measure(Path(sys.argv[2]),Path(sys.argv[3])),indent=2))
