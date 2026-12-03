"""Check exported certificates against independent local-coordinate events."""
from fractions import Fraction as F
from walker import walk


class CertificateError(ValueError):
    pass


def verify(data, cert):
    def match(field, actual, expected):
        if actual != expected:
            raise CertificateError(f'{field}: got {actual!r}, expected {expected!r}; input={data}')

    events = walk(data)
    match('input', cert['input'], data)
    match('time', cert['time'], events[-1][0])
    match('kind', cert['kind'], events[-1][2])
    match('segments.length', len(cert['segments']), len(events))
    sheet, point, time = data['sheet'], [F(data['x']), F(data['y'])], F(0)
    for i, (segment, event) in enumerate(zip(cert['segments'], events)):
        end, event_sheet, edge, px, py = event
        dest = [F(px), F(py)]
        fields = {'t0':str(time), 't1':end, 'from':list(map(str,point)),
                  'to':[px, py], 'sheet':sheet, 'edge':edge}
        match(f'event[{i}].sheet', event_sheet, sheet)
        match(f'segments[{i}].displacement', dest,
              [point[0]+(F(end)-time)*data['dx'], point[1]+(F(end)-time)*data['dy']])
        point = dest.copy()
        if edge in ('R','L','U','D'):
            horizontal = edge in ('R','L')
            perm = data['h' if horizontal else 'v']
            sheet = perm[sheet-1] if edge in ('R','U') else perm.index(sheet)+1
            axis = 0 if horizontal else 1
            point[axis] = 1-point[axis]
            fields['next_sheet'] = sheet
        elif edge == 'return':
            fields['next_sheet'] = data['sheet']
            match('return.sheet', sheet, data['sheet'])
            match('return.position', dest, [F(data['x']), F(data['y'])])
            match('vertex', cert['vertex'], None)
        else:
            fields['next_sheet'] = None
            corner = ('N' if dest[1] else 'S') + ('E' if dest[0] else 'W')
            ids = [v['id'] for v in cert['vertices'] if f'{sheet}:{corner}' in v['corners']]
            match('vertex.memberships', len(ids), 1)
            match('vertex', cert['vertex'], {'sheet':sheet, 'corner':corner, 'class':ids[0]})
        for name, expected in fields.items():
            match(f'segments[{i}].{name}', segment[name], expected)
        time = F(end)
    return events
