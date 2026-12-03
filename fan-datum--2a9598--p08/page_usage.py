"""Read actual A4 registration, usable clips and occupied longitudinal spans from a PDF."""
import argparse
import json

import fitz
from audit_artifacts import MM, read_pdf_page


def measure_usage(path):
    pages = []
    with fitz.open(path) as document:
        previous_join = None
        previous_end = None
        offset = 0
        for page in document:
            clip, lines, joins = read_pdf_page(page)
            if previous_join is not None:
                offset += previous_join - joins[0]
            previous_join = joins[-1] if joins else None
            # All six-millimetre crosses and witness ticks are in the side gutters.
            board = [(a,b) for a,b in lines if min(a[0],b[0])>32 and max(a[0],b[0])<178]
            first = max(clip[1], min(p[1] for segment in board for p in segment))
            last = min(clip[3], max(p[1] for segment in board for p in segment))
            pages.append(dict(page=page.number+1, window_mm=round(clip[3]-clip[1],3),
                covered_span_mm=round(last-first,3), trailing_blank_mm=round(clip[3]-last,3),
                overlap_previous_mm=None if previous_end is None else round(previous_end-(clip[1]+offset),3)))
            previous_end = clip[3]+offset
    return dict(pages=len(pages), joins=len(pages)-1, sheets=pages)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf")
    print(json.dumps(measure_usage(parser.parse_args().pdf),indent=2))
