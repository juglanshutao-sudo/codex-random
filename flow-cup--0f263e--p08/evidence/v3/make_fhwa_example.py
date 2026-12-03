"""Fill an official FHWA 1624 blank with the workbook p122 raw data for import testing."""
import argparse
import csv
from pathlib import Path

from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject


def main(blank, target):
    from hashlib import sha256
    expected = 'b3a1ba76caf06c7151e3eb0745c3b123f41c279a1c30b65106f3b1bb920ba6e8'
    if sha256(blank.read_bytes()).hexdigest() != expected:
        raise ValueError('Expected the FHWA 1624 draft revision 02-07 blank linked in the README')
    if target.exists():
        raise ValueError('Choose a fresh destination')
    writer = PdfWriter(clone_from=str(blank))
    values = {'ws.gen.sampleNo':'FHWA-B122','ws.gen.project':'Workbook p122 - training example',
              'ws.gen.source':'FHWA Module B, printed page 122','ws.liquid.LL':'36.3'}
    raw = Path(__file__).resolve().parents[2] / 'examples/fhwa.csv'
    with raw.open() as stream:
        for i,row in enumerate(csv.DictReader(stream),1):
            for code,key in [('cn','tin'),('nb','blows'),('A','wet_g'),('B','dry_g'),('D','tare_g')]:
                values[f'ws.liquid.{code}{i}'] = row[key]
    writer.update_page_form_field_values(writer.pages[0],values,auto_regenerate=False)
    # The official PDF exposes a radio group with separate widgets; store its A selection.
    group = next(f.get_object() for f in writer.root_object['/AcroForm']['/Fields']
                 if f.get_object().get('/T')=='method')
    group[NameObject('/V')] = NameObject('/A')
    for child in group['/Kids']:
        w = child.get_object()
        w[NameObject('/AS')] = NameObject('/A' if '/A' in w['/AP']['/N'] else '/Off')
    # A static training instance has no need for print/reset actions or live calculations.
    for obj in writer._objects:
        if isinstance(obj,DictionaryObject):
            for key in ('/A','/AA','/OpenAction','/JS','/JavaScript'):
                # Keep /A as the radio button appearance key in appearance dictionaries.
                if key!='/A' or '/Subtype' in obj:
                    obj.pop(key,None)
    with target.open('xb') as stream:
        writer.write(stream)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('blank',type=Path)
    p.add_argument('target',type=Path)
    args=p.parse_args()
    main(args.blank,args.target)
