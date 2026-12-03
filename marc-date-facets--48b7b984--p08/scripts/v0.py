"""A disposable role-semantics probe and independent MARC reader check."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from pymarc import parse_xml_to_array

source = Path(sys.argv[1])
assert hashlib.sha256(source.read_bytes()).hexdigest() == '811b6a588a67f07ae0039fdfc6eaab22de1e00e281036cad15f7e73758973608'
for element, record in zip(ET.parse(source).getroot(), parse_xml_to_array(str(source), strict=True), strict=True):
    raw = element.find("{*}controlfield[@tag='008']").text
    assert raw == record['008'].data and len(raw) == 40
    print(json.dumps([record['001'].data, raw, raw[6], raw[7:11], raw[11:15]]))
for code, left, right, year, expected in [('r',1983,1857,1900,'miss'), ('i',1765,1770,1768,'hit'), ('q',1963,1966,1964,'possible')]:
    if code == 'r':
        status = 'hit' if year in (left, right) else 'miss'
    else:
        status = ('hit' if code == 'i' else 'possible') if left <= year <= right else 'miss'
    assert status == expected
    print(code, left, right, year, status)
