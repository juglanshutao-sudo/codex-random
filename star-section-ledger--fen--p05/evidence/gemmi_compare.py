"""Compare every scalar and loop cell with Gemmi, using the unmodified deposition."""
from pathlib import Path
import sys
import gemmi

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from star_ledger import Document

for name in ["NA.cif", "survey.cif"]:
    path = root / "samples" / name
    doc = Document(path.read_bytes()).parse()
    reference = gemmi.cif.read_file(str(path))
    assert not doc.diagnostics and len(doc.blocks) == len(reference)
    pairs = rows = cells = 0
    for block, expected in zip(doc.blocks, reference):
        assert block["name"] == expected.name
        for item in block["items"]:
            if item["kind"] == "pair":
                contents = [(item["cell"], expected.find_value(item["tag"]["value"]))]
                pairs += 1
            else:
                tags = [c["value"] for c in item["columns"]]
                table = expected.find(tags)
                assert len(table) == len(item["rows"])
                rows += len(table)
                contents = [(cell, value) for row, ref_row in zip(item["rows"], table)
                            for cell, value in zip(row, ref_row)]
                cells += len(contents)
            for cell, raw in contents:
                if cell["missing"]:
                    assert raw == cell["value"]
                else:
                    assert gemmi.cif.as_string(raw) == cell["value"], (cell, raw)
    print(f"{name} Gemmi {gemmi.__version__}: {pairs} scalar values, {rows} rows, {cells} loop cells agree")
