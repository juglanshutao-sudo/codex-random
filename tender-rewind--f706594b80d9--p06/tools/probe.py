"""Test common shortcuts against independently published results before implementing."""
from pathlib import Path
import json
fixtures = Path(__file__).resolve().parents[1] / 'tests/fixtures'
def load(name):
    return json.loads((fixtures / (name + '.json')).read_text())
for case, key in [('empty-identifiermerge-array','awards'), ('empty-wholelistmerge-array','parties')]:
    first, second = load(case)
    target = load(case + '-compiled')
    if key == 'parties':
        first, second, target = (data[key][0]['additionalIdentifiers'] for data in (first,second,target))
    else:
        first, second, target = (data[key] for data in (first,second,target))
    print(f'{case}: old={first} incoming={second} oracle={target}')
    print(f'  replacing matches: {second == target}; ignoring empty matches: {first == target}')
print('single-empty-object: planning present in expected =', 'planning' in load('single-empty-object-compiled'))
