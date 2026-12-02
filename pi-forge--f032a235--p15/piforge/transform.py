"""Exact coordinate changes between independently certified nullspace bases."""
from .algebra import reduce_rows
from .model import expect, keys, parse, rational, wire
from .verify import verify


def checked_bases(raw, source, target):
    parse(raw)
    # Repeating variables are a basis choice. Both bases use the same physical table.
    table = {key:value for key,value in raw.items() if key != "repeating"}
    matrices = []
    for cert in (source, target):
        verify(table, cert)
        matrices.append([[rational(x) for x in row] for row in cert["B"]])
    return matrices


def coordinates(basis, groups, rows):
    # The certificate supplies an invertible square minor on these rows.
    k = len(rows)
    augmented = [basis[i] + groups[i] for i in rows]
    reduced, _ = reduce_rows(augmented, 2*k)
    return [row[k:] for row in reduced]


def transform(raw, source, target):
    a, b = checked_bases(raw, source, target)
    return dict(schema="pi-forge/transform/1", source_groups=source["formulas"],
                target_groups=target["formulas"],
                target_to_source=wire(coordinates(a,b,source["B_minor"]["rows"])),
                source_to_target=wire(coordinates(b,a,target["B_minor"]["rows"])))


def verify_transform(raw, source, target, report):
    a, b = checked_bases(raw, source, target)
    k = source["nullity"]
    keys(report, ("schema","source_groups","target_groups","target_to_source","source_to_target"))
    expect(report["schema"] == "pi-forge/transform/1" and
           report["source_groups"] == source["formulas"] and
           report["target_groups"] == target["formulas"], "transform basis labels disagree")
    for label, basis, groups in (("target_to_source",a,b), ("source_to_target",b,a)):
        matrix = report[label]
        expect(isinstance(matrix,list) and len(matrix)==k and
               all(isinstance(row,list) and len(row)==k for row in matrix), "invalid transform shape")
        matrix = [[rational(x) for x in row] for row in matrix]
        for i, row in enumerate(basis):
            for j in range(k):
                expect(sum(v*matrix[l][j] for l,v in enumerate(row)) == groups[i][j],
                       f"{label}: exponent mismatch at {source['variables'][i]}, group {j+1}")
    return {"verified":True, "field":"Q", "nullity":k}
