#!/usr/bin/env python3
"""Make darkroom exposure cards and reconstruct a real run from its mask positions."""
import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from xml.etree.ElementTree import Element, SubElement, tostring

STEPS = ('1/12', '1/6', '1/4', '1/3', '1/2', '1')
TICKS = ('0.01', '0.1', '1')
FIELDS = {'version', 'base', 'step', 'bands', 'tick'}
ALPHABET = 'ABCDEFGHIJKL'
D = Decimal


def seconds(value, label):
    value = str(value)
    if not re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,3})?', value):
        raise ValueError(f'{label} requires positive seconds with up to 3 decimals')
    number = D(value)
    if not 0 < number <= 3600:
        raise ValueError(f'{label} must be above zero and at most 3600 s')
    return number


def fmt(number):
    return format(number.normalize(), 'f')


@dataclass(frozen=True)
class Plan:
    base: Decimal
    step: str
    bands: int
    tick: Decimal
    totals: tuple

    @classmethod
    def from_data(cls, data):
        if (not isinstance(data, dict) or set(data) != FIELDS or
                type(data['version']) is not int or data['version'] != 1):
            raise ValueError('expected a version 1 Stopstrip plan with base, step, bands and tick')
        base = seconds(data['base'], 'base')
        step, bands, tick = data['step'], data['bands'], data['tick']
        if step not in STEPS or type(bands) is not int or not 2 <= bands <= 12:
            raise ValueError('choose a listed stop step and 2 to 12 bands')
        if tick not in TICKS:
            raise ValueError('choose a timer tick of 0.01, 0.1 or 1 s')
        quantum = D(tick)
        ratio = Fraction(step)
        # Compute each exponent from the fraction, preserving exact whole stops.
        totals = []
        for i in range(bands):
            power = D(i * ratio.numerator) / ratio.denominator
            total = (base * (D(2) ** power)).quantize(quantum, rounding=ROUND_HALF_UP)
            if total <= (totals[-1] if totals else 0):
                raise ValueError('bands collapse at this timer tick; use a finer tick or a longer base')
            if total > 3600:
                raise ValueError('last exposure exceeds 3600 s; reduce band count, base or step')
            totals.append(total)
        return cls(base, step, bands, quantum, tuple(totals))

    @property
    def letters(self):
        return ALPHABET[:self.bands]

    @property
    def plan_id(self):
        # Use canonical settings so reformatting JSON or decimal text preserves identity.
        fields = ("stopstrip-v1", fmt(self.base), self.step, str(self.bands), fmt(self.tick))
        digest = hashlib.sha256("|".join(fields).encode("ascii")).hexdigest().upper()
        return digest[:6] + "-" + digest[6:12]

    def pulses(self):
        previous = D(0)
        for covered, target in enumerate(self.totals):
            yield covered, target - previous, target
            previous = target


def read_plan(path):
    with open(path, encoding='utf-8') as source:
        return Plan.from_data(json.load(source))


def write_new(path, content):
    """Expose a fully written file with atomic create-if-absent semantics."""
    output = Path(path)
    temp = tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=output.parent, delete=False)
    temp_path = temp.name
    try:
        with temp:
            temp.write(content)
        try:
            os.link(temp_path, output)
        except FileExistsError:
            raise ValueError(f'{output} already exists; choose a new output name') from None
    finally:
        os.unlink(temp_path)


def worksheet(plan):
    lines = [f'STOPSTRIP / STOPWATCH SHEET    Plan {plan.plan_id}', f'Left to right: {" ".join(plan.letters)}',
             'Lamp OFF to set opaque card. Cover from LEFT. Reset timer for each burst.',
             'Step | Cover left | Open bands | Lamp on (s) | Cumulative on (s)']
    for i, duration, total in plan.pulses():
        lines.append(f'{i+1:>4} | {i:>10} | {plan.letters[i:]:<10} | '
                     f'{fmt(duration):>11} | {fmt(total):>17}')
    lines.append('Log actual lamp seconds and number covered from left after each burst.')
    return '\n'.join(lines)


def card(plan):
    svg = Element('svg', xmlns='http://www.w3.org/2000/svg', width='210mm',
                  height='297mm', viewBox='0 0 210 297')
    SubElement(svg, 'title').text = 'Stopstrip darkroom exposure card'
    SubElement(svg, 'desc').text = ('Left-to-right paper bands. Covered bands are dark. '
                                    'Stop the lamp before each card movement.')

    def node(parent, tag, **attrs):
        return SubElement(parent, tag, {k.replace('_','-'): str(v) for k,v in attrs.items()})

    def label(x, y, value, size=3.6, weight=400, anchor='start', parent=svg):
        node(parent, 'text', x=x, y=y, font_size=size, font_weight=weight,
             text_anchor=anchor, fill='#161616', font_family='DejaVu Sans, sans-serif').text = str(value)

    def line(x1, y1, x2, y2, weight=.35):
        node(svg, 'line', x1=x1, y1=y1, x2=x2, y2=y2, stroke='#444', stroke_width=weight)

    node(svg, 'rect', x=0, y=0, width=210, height=297, fill='white')
    label(12, 18, 'Stopstrip', 9.3, 700)
    label(198, 17, 'DARKROOM  /  TEST STRIP', 3.2, 700, 'end')
    line(12, 23, 198, 23, .65)
    label(12, 32, f'Shortest {fmt(plan.base)} s    /    {plan.step} stop    /    '
                  f'{plan.bands} bands    /    Timer tick {fmt(plan.tick)} s', 4.3)
    label(12, 42, 'Read your processed strip from left to right', 4.2, 700)
    width = 186 / plan.bands
    for i, target in enumerate(plan.totals):
        x = 12 + i*width
        node(svg, 'rect', x=x, y=46, width=width, height=14, stroke='#333',
             stroke_width=.35, fill='white')
        label(x+width/2, 52, plan.letters[i], 4.6, 700, 'middle')
        label(x+width/2, 57.7, fmt(target)+' s', 3.1, anchor='middle')
    label(12, 71, 'Lamp OFF to move the card. Cover bands from the LEFT.', 4.3, 700)
    label(12, 78, 'Dark cells = covered. White cells = open. Restart the timer for every burst.', 3.6)
    label(12, 89, 'Step', 3.3, 700)
    label(25, 89, 'Card position', 3.3, 700)
    label(73, 89, 'Cover', 3.3, 700)
    label(91, 89, 'Burst s', 3.3, 700)
    label(117, 89, 'Total on s', 3.3, 700)
    label(150, 89, 'Actual s', 3.3, 700)
    label(178, 89, 'Covered #', 3.3, 700)
    line(12, 92, 198, 92)
    height = min(18, 145/plan.bands)
    for i, duration, total in plan.pulses():
        y = 92 + height*i
        row = node(svg, 'g', **{'class': 'exposure'}, data_seconds=fmt(duration), data_total=fmt(total))
        mid = y + height/2
        label(12, mid+1.5, i+1, 4.4, 700, parent=row)
        cell = 42/plan.bands
        for k in range(plan.bands):
            node(row, 'rect', x=25+k*cell, y=mid-2.8, width=cell, height=5.6,
                 fill='#333' if k<i else 'white', stroke='#333', stroke_width=.35,
                 data_state='covered' if k<i else 'open')
        label(73, mid+1.5, i, 4.2, parent=row)
        label(91, mid+1.5, fmt(duration), 4.3, 700, parent=row)
        label(117, mid+1.5, fmt(total), 4.2, parent=row)
        line(150, mid+2, 170, mid+2)
        line(178, mid+2, 198, mid+2)
        line(12, y+height, 198, y+height, .19)
    foot = 105+height*plan.bands
    label(12, foot, 'After processing', 4.5, 700)
    label(12, foot+8, 'Selected band ______      Actual exposure ______ s      Filter / aperture _________________', 3.7)
    label(12, foot+16, 'Record one line per actual burst, including repeats. Count covered bands from the left.', 3.4)
    line(12, 278, 198, 278)
    label(12, 285, f'STOPSTRIP LEDGER    /    Plan {plan.plan_id}', 3.3)
    label(198, 285, 'A4    /    Print at 100%', 3.3, anchor='end')
    return tostring(svg, encoding='unicode') + '\n'


def audit(plan, path):
    totals = [D(0)] * plan.bands
    with open(path, encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, strict=True)
        header = next(reader, None)
        if header and header[0] == 'stopstrip_plan':
            if header != ['stopstrip_plan', plan.plan_id]:
                raise ValueError('plan ID mismatch; check the code on the printed card')
            header = next(reader, None)
        else:
            print('stopstrip: legacy journal; plan identity unconfirmed', file=sys.stderr)
        if header != ['seconds','covered_left']:
            raise ValueError('CSV header must be seconds,covered_left')
        bursts = 0
        for fields in reader:
            if not fields:
                continue
            label = f'line {reader.line_num}'
            if len(fields) != 2:
                raise ValueError(f'{label}: expected seconds and covered_left')
            duration = seconds(fields[0].strip(), label)
            count = fields[1].strip()
            if not re.fullmatch(r'[0-9]{1,2}', count) or int(count) > plan.bands:
                raise ValueError(f'{label}: covered_left must be an integer from 0 to {plan.bands}')
            for i in range(int(count), plan.bands):
                totals[i] += duration
            bursts += 1
        if not bursts:
            raise ValueError('record at least one actual burst')
    return totals


def report(plan, actual, csv_mode):
    rows = [['band','planned_s','actual_s','delta_s']]
    for band, planned, total in zip(plan.letters, plan.totals, actual):
        delta = total - planned
        rows.append([band, fmt(planned), fmt(total), ('+' if delta>0 else '')+fmt(delta)])
    if csv_mode:
        output = io.StringIO()
        csv.writer(output, lineterminator='\n').writerows(rows)
        return output.getvalue().rstrip('\n')
    return '\n'.join('  '.join(f'{field:>10}' for field in row) for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    create = subs.add_parser('plan', help='save a new left-to-right exposure plan')
    create.add_argument('--base', required=True, help='shortest desired exposure in seconds')
    create.add_argument('--step', choices=STEPS, default='1/3', help='stop interval')
    create.add_argument('--bands', type=int, default=5, help='number of paper bands (2-12)')
    create.add_argument('--tick', choices=TICKS, default='0.1', help='timer resolution in seconds')
    create.add_argument('--out', required=True, help='new JSON plan path')
    print_card = subs.add_parser('card', help='write an A4 SVG worksheet')
    print_card.add_argument('plan')
    print_card.add_argument('--out', required=True)
    subs.add_parser('sheet', help='print the stopwatch instructions').add_argument('plan')
    journal = subs.add_parser('journal', help='create a blank CSV bound to this exposure plan')
    journal.add_argument('plan')
    journal.add_argument('--out', required=True)
    check = subs.add_parser('audit', help='reconstruct actual exposures from a CSV journal')
    check.add_argument('plan')
    check.add_argument('journal')
    check.add_argument('--csv', action='store_true', help='machine-readable report')
    args = parser.parse_args()
    try:
        if args.command == 'plan':
            data = dict(version=1, base=args.base, step=args.step, bands=args.bands, tick=args.tick)
            plan = Plan.from_data(data)
            write_new(args.out, json.dumps(data, indent=2)+'\n')
            print(worksheet(plan))
        else:
            plan = read_plan(args.plan)
            if args.command == 'card':
                write_new(args.out, card(plan))
                print(args.out)
            elif args.command == 'journal':
                write_new(args.out, f'stopstrip_plan,{plan.plan_id}\nseconds,covered_left\n')
                print(args.out)
            elif args.command == 'sheet':
                print(worksheet(plan))
            else:
                print(report(plan, audit(plan, args.journal), args.csv))
    except (ValueError, OSError, csv.Error, InvalidOperation) as error:
        parser.exit(2, f'stopstrip: {error}\n')


if __name__ == '__main__':
    main()
