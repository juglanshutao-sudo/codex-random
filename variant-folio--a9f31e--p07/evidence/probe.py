"""V0. Show why flattening apparatus text or matching only outer @wit loses information."""
from lxml import etree as ET

node = ET.fromstring(b'<app><rdg wit="#C">other</rdg><rdg><app><rdg wit="#A">one</rdg><rdg wit="#B"/></app></rdg></app>')
for wit, expected in [('A', 'one'), ('B', ''), ('C', 'other'), ('D', None)]:
    found = node.xpath('.//rdg[contains(concat(" ",normalize-space(@wit)," "),$sig)]', sig=f' #{wit} ')
    actual = ''.join(found[0].itertext()) if len(found) == 1 else None
    print(wit, 'direct', len([r for r in node if f'#{wit}' in r.get('wit', '').split()]),
          'matched', len(found), 'reading', repr(actual))
    assert actual == expected
print('raw flattening:', ''.join(node.itertext()))
