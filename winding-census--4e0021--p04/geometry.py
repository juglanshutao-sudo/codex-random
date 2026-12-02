"""Exact winding area in a Cartesian plane with counterclockwise winding positive."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations, pairwise
import re


def rational(value):
    if type(value) is int:
        return Fraction(value)
    if isinstance(value, str) and re.fullmatch(r"[+-]?[0-9]+(?:/[0-9]+)?", value):
        try:
            return Fraction(value)
        except ZeroDivisionError:
            pass
    raise ValueError("coordinates must be integers or strings such as '-3/7' with nonzero denominator")


def read_contours(document):
    raw = document.get("contours") if isinstance(document, dict) else None
    if not isinstance(raw, list) or not raw:
        raise ValueError("provide a nonempty 'contours' array")
    contours = []
    for number, contour in enumerate(raw, 1):
        if not isinstance(contour, list) or len(contour) < 3:
            raise ValueError(f"contour {number} needs at least three point entries")
        points = []
        for j, point in enumerate(contour, 1):
            if not isinstance(point, list) or len(point) != 2:
                raise ValueError(f"contour {number}, point {j} needs two coordinates")
            try:
                points.append(tuple(map(rational, point)))
            except ValueError as error:
                raise ValueError(f"contour {number}, point {j}: {error}") from error
        contours.append(points)
    return contours


def edges(contours):
    for contour in contours:
        yield from pairwise(contour)
        yield contour[-1], contour[0]


def winding_at(contours, point):
    """Independent upward ray; None means the query touches the input path."""
    x, y = point
    winding = 0
    for (ax, ay), (bx, by) in edges(contours):
        cross = (bx-ax)*(y-ay) - (by-ay)*(x-ax)
        if cross == 0 and min(ax,bx) <= x <= max(ax,bx) and min(ay,by) <= y <= max(ay,by):
            return None
        if ax <= x < bx and cross < 0:
            winding -= 1
        elif bx <= x < ax and cross > 0:
            winding += 1
    return winding


@dataclass(frozen=True)
class EdgeLine:
    bottom: Fraction
    top: Fraction
    slope: Fraction
    intercept: Fraction
    delta: int

    def x(self, y):
        return self.slope*y + self.intercept


def prepare(contours):
    heights = {y for path in contours for _,y in path}
    lines = []
    for (ax,ay), (bx,by) in edges(contours):
        if ay != by:
            slope = (bx-ax)/(by-ay)
            lines.append(EdgeLine(min(ay,by), max(ay,by), slope,
                                  ax-slope*ay, 1 if ay>by else -1))
    for left, right in combinations(lines, 2):
        if left.slope == right.slope:
            continue
        bottom, top = max(left.bottom,right.bottom), min(left.top,right.top)
        if bottom < top:
            y = (right.intercept-left.intercept)/(left.slope-right.slope)
            if bottom < y < top:
                heights.add(y)
    return lines, sorted(heights)


def bands_with_winding(lines, heights):
    for bottom, top in pairwise(heights):
        y = (bottom+top)/2
        groups = defaultdict(int)
        for line in lines:
            if line.bottom < y < line.top:
                groups[line.x(y)] += line.delta
        winding = 0
        positions = sorted(groups)
        for left, right in pairwise(positions):
            winding += groups[left]
            # Band width is linear in y. Its midpoint value integrates exactly.
            yield bottom, top, (left+right)/2, y, winding, (top-bottom)*(right-left)
        if positions and winding + groups[positions[-1]] != 0:
            raise ArithmeticError("horizontal scan failed to return to exterior winding")


def analyze(contours, include_bands=False):
    lines, heights = prepare(contours)
    totals = defaultdict(Fraction)
    witnesses = {}
    certificates = []
    band_count = 0
    for bottom, top, x, y, winding, area in bands_with_winding(lines, heights):
        band_count += 1
        point = [str(x), str(y)]
        if winding:
            totals[winding] += area
            witnesses.setdefault(winding, point)
        if include_bands:
            certificates.append(dict(y_interval=[str(bottom),str(top)], point=point,
                                     winding=winding, area=str(area)))
    signed = sum((k*area for k,area in totals.items()), Fraction())
    shoelace = sum((ax*by-bx*ay for (ax,ay),(bx,by) in edges(contours)), Fraction())/2
    if signed != shoelace:
        raise ArithmeticError("integrated winding differs from directed shoelace area")
    nonzero = sum(totals.values(), Fraction())
    evenodd = sum((area for k,area in totals.items() if k%2), Fraction())
    example = next((dict(winding=k, point=witnesses[k]) for k in sorted(witnesses) if k%2==0), None)
    result = dict(area_by_winding={str(k):str(totals[k]) for k in sorted(totals)},
                  nonzero_area=str(nonzero), evenodd_area=str(evenodd),
                  disagreement_area=str(nonzero-evenodd), signed_area=str(signed),
                  disagreement_witness=example,
                  class_witnesses={str(k):witnesses[k] for k in sorted(witnesses)},
                  cuts_y=list(map(str,heights)), bounded_band_count=band_count)
    if include_bands:
        result["bands"] = certificates
    return result
