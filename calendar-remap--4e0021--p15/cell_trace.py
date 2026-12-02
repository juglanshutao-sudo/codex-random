"""Render a selected target cell's exact inputs and compare the reconstructed result."""
from fractions import Fraction as F

from calendar_axis import first, year_of


def bound(cal, ordinal):
    year = year_of(cal, ordinal)
    return {"year": year, "days_since_january_1": str(ordinal-first(cal, year))}


def interval(cal, pair):
    return [bound(cal, day) for day in pair]


def explain(trace, src_cal, src, values, method, dst_cal, dst, rows, units):
    cells = []
    for index, pieces in sorted(trace.items()):
        strict, known, fraction, count = rows[index]
        width = dst[index][1] - dst[index][0]
        observed = fraction * width
        missing = F(0)
        contributions = []
        weighted_total = F(0)
        for piece in pieces:
            i = piece.source_index
            value = values[i]
            weight = contribution = None
            if value is None:
                missing += piece.target_days
            else:
                weight = piece.source_cell_fraction if method == "sum" else piece.target_days / observed
                contribution = value * weight
                weighted_total += contribution
            contributions.append(dict(
                source_index=i, source_bounds=interval(src_cal, src[i]),
                source_value=str(value) if value is not None else None, year=piece.year,
                overlap_year_phase=[str(piece.left_phase), str(piece.right_phase)],
                source_cell_fraction=str(piece.source_cell_fraction),
                target_overlap_days=str(piece.target_days),
                weight=str(weight) if weight is not None else None,
                contribution=str(contribution) if contribution is not None else None))
        unbounded = width-observed-missing
        if unbounded < 0 or (known is not None and known != weighted_total):
            raise ValueError(f"exact trace failed to reconstruct target cell {index}")
        cells.append(dict(target_index=index, target_bounds=interval(dst_cal, dst[index]),
                          known_component=str(known) if known is not None else None,
                          strict_value=str(strict) if strict is not None else None,
                          coverage=str(fraction), contributor_count=count, observed_target_days=str(observed),
                          missing_source_target_days=str(missing), gap_target_days=str(unbounded),
                          intersections=contributions))
    return dict(indexing="zero-based input/output row", intervals="half-open",
                bounds="year and exact days elapsed since January 1 in the stated calendar",
                policy="fractional model year", source_calendar=src_cal, target_calendar=dst_cal,
                method=method, units=units,
                weight_definition=("fraction of entire source cell duration" if method == "sum"
                                   else "overlap target days divided by observed target days in target cell"),
                cells=cells)
