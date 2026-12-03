"""Create a synthetic MARCXML regression shelf with transcribed LOC date examples."""
from pathlib import Path
from xml.etree import ElementTree as E

root = Path(__file__).resolve().parents[1]
NS = '{http://www.loc.gov/MARC21/slim}'
E.register_namespace('', NS[1:-1])
collection = E.Element(NS + 'collection')
specs = [
    ('loc-r', 'r19831857'), ('loc-r-unknown', 'r1966uuuu'), ('loc-t', 't19821949'),
    ('loc-p', 'p19821967'), ('loc-q', 'q19631966'), ('loc-i', 'i17651770'),
    ('loc-i-one', 'i19881988'), ('loc-k', 'k17961896'), ('loc-c', 'c195u9999'),
    ('loc-d', 'd19uu1929'), ('loc-u', 'u1948uuuu'), ('loc-e', 'e197705  '),
    ('loc-n', 'nuuuuuuuu'), ('loc-bce', 'b        '), ('loc-m', 'm19721975'),
    ('synthetic-uncoded', '|||||||||'), ('synthetic-wildcard', 's19u5    '),
    ('synthetic-backwards', 'i19881986'), ('synthetic-fill', 's19|0    '),
    ('synthetic-short', 's'), ('synthetic-duplicate', 's1957    '),
    (None, 's1964    '), ('synthetic-late-original', 'r19551965'),
]
for key, dates in specs:
    rec = E.SubElement(collection, NS + 'record')
    if key:
        E.SubElement(rec, NS + 'controlfield', tag='001').text = key
    raw = '261203' + dates + ' ' * 25
    E.SubElement(rec, NS + 'controlfield', tag='008').text = raw
    if key == 'synthetic-duplicate':
        E.SubElement(rec, NS + 'controlfield', tag='008').text = '261203s1982' + ' ' * 29
E.indent(collection)
E.ElementTree(collection).write(root / 'examples/shelf.xml', encoding='utf-8', xml_declaration=True)
