"""Optional independent parser comparison for the KiCad-exported fixtures."""

from math import isclose
from pathlib import Path
import warnings

from gerbonara.excellon import ExcellonFile
from gerbonara.graphic_objects import Flash, Line

from drill_register import parse


def gerbonara_geometry(path):
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always", SyntaxWarning)
        source = ExcellonFile.open(path)
    output = []
    for shape in source.objects:
        diameter = shape.aperture.unit.convert_to("mm", shape.aperture.diameter)
        if isinstance(shape, Flash):
            point = (shape.unit.convert_to("mm", shape.x), shape.unit.convert_to("mm", shape.y))
            output.append(("hole", diameter, *point, *point))
        elif isinstance(shape, Line):
            start, end = sorted((
                (shape.unit.convert_to("mm", shape.x1), shape.unit.convert_to("mm", shape.y1)),
                (shape.unit.convert_to("mm", shape.x2), shape.unit.convert_to("mm", shape.y2)),
            ))
            output.append(("slot", diameter, *start, *end))
        else:
            raise AssertionError(f"{path}: unexpected Gerbonara geometry {shape!r}")
    return sorted(output), len(captured)


def register_geometry(path, role):
    report = parse(path.read_text(encoding="utf-8"), role)
    return sorted(
        (feature.kind, float(feature.diameter), *map(float, start), *map(float, end))
        for feature in report.features
        for start, end in [sorted((feature.start, feature.end))]
    )


def main():
    examples = Path(__file__).parent / "examples"
    for folder in (examples, examples / "route-inch"):
        for role in ("PTH", "NPTH"):
            path = folder / f"alignment-{role}.drl"
            reference, warning_count = gerbonara_geometry(path)
            actual = register_geometry(path, role)
            if len(actual) != len(reference):
                raise AssertionError(f"{path}: count {len(actual)} != {len(reference)}")
            delta = 0.0
            for row, expected in zip(actual, reference):
                if row[0] != expected[0]:
                    raise AssertionError(f"{path}: geometry {row[0]} != {expected[0]}")
                for value, target in zip(row[1:], expected[1:]):
                    if not isclose(value, target, rel_tol=0, abs_tol=1e-12):
                        raise AssertionError(f"{path}: geometry value {value} != {target} mm")
                    delta = max(delta, abs(value - target))
            print(f"{path.relative_to(examples.parent)}: {len(actual)} shapes matched; "
                  f"maximum absolute difference {delta:.3g} mm; {warning_count} reference warning(s)")


if __name__ == "__main__":
    main()
