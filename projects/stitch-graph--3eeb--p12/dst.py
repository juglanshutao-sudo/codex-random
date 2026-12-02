"""Tajima DST encoder for the physical needle coordinates in a compiled plan.

All motion is expressed on the input's 0.1 mm lattice. The Y axis of the DST
coordinate system points up. Each balanced ternary axis has five weights.
"""
import math
import unicodedata


X_PLUS = ((0, 0), (1, 0), (0, 2), (1, 2), (2, 2))
Y_PLUS = ((0, 7), (1, 7), (0, 5), (1, 5), (2, 5))


def motion(dx, dy, jump):
    record = [0, 0, 0x83 if jump else 0x03]
    for value, fields, negative_shift in ((dx, X_PLUS, 1), (-dy, Y_PLUS, -1)):
        for byte, positive_bit in fields:
            digit = (value + 1) % 3 - 1
            value = (value - digit) // 3
            if digit:
                bit = positive_bit if digit > 0 else positive_bit + negative_shift
                record[byte] |= 1 << bit
        if value:
            raise ValueError('DST motion exceeds native axis limit')
    return bytes(record)


def encode(plan):
    records = bytearray()
    pos = (0, 0)
    xs, ys = [0], [0]
    colors = 0
    for cmd in plan['commands']:
        op = cmd['op']
        if op == 'LOAD':
            continue
        if op == 'COLOR':
            colors += 1
            records.extend(b'\0\0\xc3')
            continue
        if op == 'END':
            break
        dest = (round(cmd['x_mm'] * 10), round(cmd['y_mm'] * 10))
        dx, dy = dest[0] - pos[0], dest[1] - pos[1]
        parts = max(1, math.ceil(max(abs(dx), abs(dy)) / 121)) if op == 'JUMP' else 1
        prev = pos
        for i in range(1, parts + 1):
            here = (pos[0] + round(dx * i / parts), pos[1] + round(dy * i / parts))
            records.extend(motion(here[0]-prev[0], here[1]-prev[1], op == 'JUMP'))
            prev = here
        pos = dest
        xs.append(pos[0])
        ys.append(-pos[1])
    label = unicodedata.normalize('NFKD',plan['name']).encode('ascii','ignore').decode().strip()[:16] or 'STITCH GRAPH'
    fields = [f'LA:{label:<16}',f'ST:{len(records)//3:7d}',f'CO:{colors:3d}',
              f'+X:{max(xs):5d}',f'-X:{-min(xs):5d}',f'+Y:{max(ys):5d}',f'-Y:{-min(ys):5d}',
              f'AX:{"+" if pos[0]>=0 else "-"}{abs(pos[0]):5d}',
              f'AY:{"+" if pos[1]<=0 else "-"}{abs(pos[1]):5d}',
              'MX:+    0','MY:+    0','PD:******']
    header = ('\r'.join(fields)+'\r\x1a').encode('ascii').ljust(512,b' ')
    return header + records + b'\0\0\xf3'
