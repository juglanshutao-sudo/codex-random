"""V0 feasibility probe: a last-ID-wins dictionary loses ambiguous targets."""
from collections import defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

root = ET.parse(Path(__file__).resolve().parents[1] / 'examples/galley.xml')
targets = defaultdict(list)
for element in root.iter():
    if 'id' in element.attrib:
        targets[element.attrib['id']].append(element.tag)
edges = [(token, targets.get(token, [])) for xref in root.iter('xref')
         for token in xref.get('rid', '').split()]
assert edges == [('morning', ['fig']), ('noon', ['fig']), ('noon', ['fig']),
                 ('survey', ['ref']), ('missing', []), ('lobby', ['fig', 'fig'])]
print('Ordered target tokens and their candidate element kinds')
for token, hits in edges:
    print(token, hits)
