"""Compare all deposited cell blocks to Gemmi and the reconstructed public sample."""
import hashlib
import json
from pathlib import Path
import sys
import gemmi

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from cif_input import AXES, TAGS, parse
from volume import review

path = Path(sys.argv[1])
source = path.read_bytes()
document = gemmi.cif.read_file(str(path))
blocks = parse(source.decode())
results = []
for name, fields in blocks.items():
    if not fields:
        continue
    report = review(name, fields)
    assert report['status'] == 'calculated', report
    ref_block = document.find_block(name)
    cell = gemmi.UnitCell(*(gemmi.cif.as_number(ref_block.find_value(TAGS[k])) for k in AXES))
    error = report['volume_A3'] - cell.volume
    assert abs(error) < 1e-8
    results.append(dict(block=name, cell_volume_A3=report['volume_A3'], gemmi_A3=cell.volume,
                        difference_A3=error, model_su_A3=report['su_A3'],
                        CELLV01=report['CELLV01']['level'], CELLV02=report['CELLV02']['level']))
sample = parse((root/'examples/compound_2.cif').read_text())['compound_2']
assert all(sample[k].text == blocks['compound_2'][k].text for k in TAGS)
print(json.dumps(dict(doi='10.1107/S2053229624004534/jx3083sup1.cif',
                      sha256=hashlib.sha256(source).hexdigest(), bytes=len(source),
                      gemmi=gemmi.__version__, all_blocks=list(blocks),
                      matched_example_tokens=len(sample), comparison=results),indent=2))
