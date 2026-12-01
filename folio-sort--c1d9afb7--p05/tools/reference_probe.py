"""Inventory the public LOC examples using independent reference libraries."""
import argparse
import hashlib
from pathlib import Path
import pymarc
from stdnum import isbn

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('files', nargs='+', type=Path)
    for path in parser.parse_args().files:
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
        for nr, rec in enumerate(pymarc.parse_xml_to_array(str(path)), 1):
            raw = [sf.value for field in rec.get_fields('020') for sf in field if sf.code == 'a']
            print(nr, '001=', repr(rec['001'].data), '003=', repr(rec['003'].data if rec.get('003') else None),
                  '020$a=', repr(raw), 'canonical=', isbn.to_isbn13(rec.isbn) if rec.isbn else None)
if __name__ == '__main__':
    main()
