"""Symmetric inward bellows in the top plane, with ideal zero-thickness creases."""
import math

from scene import size


def span_checks(scene):
    width, _ = size(scene)
    spans = []
    for number, layer in enumerate(scene['layers'][1:], start=1):
        gap = layer['gap_before_mm']
        clearance = width - gap
        if math.isclose(clearance, 0, abs_tol=1e-9):
            status = 'touch_at_flat'
            contact = 0
        elif clearance < 0:
            status = 'collision'
            contact = math.sqrt((gap-width)*(gap+width))
        else:
            status = 'clear'
            contact = None
        spans.append(dict(from_layer=number, to_layer=number+1, width_mm=width,
                          gap_mm=gap, status=status, flat_clearance_mm=clearance,
                          first_contact_separation_mm=contact))
    return spans


def description(span):
    pair = f'L{span["from_layer"]:02d}-L{span["to_layer"]:02d}'
    lead = f'{pair} | width {span["width_mm"]:g} mm, span {span["gap_mm"]:g} mm'
    if span['status'] == 'collision':
        return f'{lead} | COLLISION at {span["first_contact_separation_mm"]:.3f} mm separation.'
    if span['status'] == 'touch_at_flat':
        return f'{lead} | TOUCH at flat closure. Zero clearance.'
    return f'{lead} | {span["flat_clearance_mm"]:g} mm clearance when flat.'
