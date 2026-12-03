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


def fold_study(scene):
    """All spans move with the same separation fraction until the first contact."""
    spans = span_checks(scene)
    floor_fraction = max((s['first_contact_separation_mm'] or 0)/s['gap_mm'] for s in spans)
    requested = scene.get('opening_fraction', .5)
    cases = []
    for name, target in [('selected', requested), ('closure_limit', 0)]:
        fraction = max(floor_fraction, target)
        bays = []
        for span in spans:
            width, gap = span['width_mm'], span['gap_mm']
            separation = fraction*gap
            # A rigid half-strip runs from a plate root to the crease at mid-depth.
            reach = math.sqrt(max(0, (gap-separation)*(gap+separation)))/2
            clearance = width-2*reach
            if abs(clearance) < 1e-9:
                clearance = 0.
            bays.append(dict(from_layer=span['from_layer'], to_layer=span['to_layer'],
                             separation_mm=separation, left_tip_x_mm=reach,
                             right_tip_x_mm=width-reach, tip_depth_mm=separation/2,
                             clearance_mm=clearance))
        cases.append(dict(name=name, requested_fraction=target, achieved_fraction=fraction,
                          contact_limited=target<floor_fraction, total_depth_mm=sum(b['separation_mm'] for b in bays),
                          minimum_clearance_mm=min(b['clearance_mm'] for b in bays), spans=bays))
    return dict(sheet_width_mm=spans[0]['width_mm'],first_contact_fraction=floor_fraction,
                cases=cases)
