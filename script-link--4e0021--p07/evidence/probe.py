"""V0 question: can equal occurrence numbers alone identify a reciprocal pair?"""
from collections import defaultdict
from xml.etree import ElementTree as ET

source = """<record xmlns="http://www.loc.gov/MARC21/slim">
<datafield tag="245"><subfield code="6">880-01</subfield></datafield>
<datafield tag="880"><subfield code="6">245-01/$1</subfield></datafield>
<datafield tag="880"><subfield code="6">245-01/Cyrl</subfield></datafield>
<datafield tag="880"><subfield code="6">100-01/(N</subfield></datafield>
<datafield tag="880"><subfield code="6">245-00/$1</subfield></datafield></record>"""
fields = ET.fromstring(source)
by_number = defaultdict(list)
for number, field in enumerate(fields, 1):
    target, occurrence = field[0].text.split('/')[0].split('-')
    by_number[occurrence].append((number, field.get('tag'), target))
for occurrence, members in by_number.items():
    if occurrence == '00':
        print('00 explicitly unlinked:', [i for i, _, _ in members])
    else:
        base = next(item for item in members if item[1] != '880')
        print('occurrence-only candidates:', [i for i, tag, tar in members if tag == '880'])
        print('reciprocal candidates:', [i for i, tag, tar in members if tag == base[2] and tar == base[1]])
        print('conflicting alternate:', [i for i, tag, tar in members if tag == '880' and tar != base[1]])
