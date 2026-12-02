#!/usr/bin/env python3
"""Cross Slot — offline crossword editorial desk."""
import argparse
import json
import os
from pathlib import Path
import shlex
import sys
import tempfile
from audit import PuzzleError, audit, prepare, validate_lock


def read_text(path):
    with path.open('rb') as stream:
        data = stream.read(4_000_001)
    if len(data) > 4_000_000:
        raise PuzzleError(f'{path} exceeds the 4 MB input limit')
    return data.decode('utf-8-sig')


def budget_value(text):
    value = int(text)
    if not 0 <= value <= 100_000:
        raise ValueError('Search budget must be between 0 and 100000 nodes')
    return value


def write_json(path, obj, protected):
    if path.resolve() in protected:
        raise PuzzleError('Choose an output path different from the puzzle and lexicon inputs')
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix='.cross-slot-', delete=False) as fh:
            tmp = Path(fh.name)
            json.dump(obj, fh, indent=2, ensure_ascii=False)
            fh.write('\n')
        os.replace(tmp, path)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


def label(cell):
    return f'r{cell[0]}c{cell[1]}'


def summary(report):
    match, exact = report['matching'], report['exact']
    print(f"Cross Slot | {report['puzzle']['title']}")
    print(f"{len(report['slots'])} slots / {len(report['crossings'])} crossings / "
          f"{len(report['puzzle']['words'])} unique words ({report['duplicate_words_removed']} duplicates removed)")
    print(f"Local checks = {report['local_status']}   Distinct assignment = {match['size']}/{len(report['slots'])}")
    if match['hall']:
        h = match['hall']
        print(f"Hall shortage {h['shortage']}: {{{', '.join(h['slots'])}}} needs {len(h['slots'])} "
              f"distinct words, neighborhood = {{{', '.join(h['words'])}}}")
    print(f"Style = {report['style']}   Diagnostics = {len(report['diagnostics'])}")
    for d in report['diagnostics']:
        positions = d.get('cells') or [d['cell']]
        cause = f" (step {d['trace_step']}, neighbor {d['neighbor']})" if 'trace_step' in d else ''
        print(f"  {d['code']} {d.get('slot', '')} @ {', '.join(map(label, positions))}{cause}")
    print(f"Exact search = {exact['status']}   Nodes = {exact['nodes']}/{exact['budget']}")
    if exact['solution']:
        print('\n'.join('  ' + line for line in exact['solution']['grid']))
    elif report['local_status'] == 'checks-pass':
        print('A covering matching only certifies distinct choices. A complete fill requires all crossings to agree.')


def inspect_slot(report, slot):
    slot = slot.upper()
    if slot not in report['slots']:
        raise PuzzleError(f"Unknown slot {slot}. Available: {', '.join(report['slots'])}")
    data = report['slots'][slot]
    lock = report['puzzle']['locks'].get(slot)
    print(f"{slot}  {data['pattern']}  {label(data['cells'][0])}–{label(data['cells'][-1])}"
          + (f'  locked={lock}' if lock else ''))
    print('Unchecked cells = ' + (', '.join(map(label, data['unchecked'])) or 'none'))
    print('Initial = ' + (', '.join(data['initial']) or '∅'))
    print('Surviving = ' + (', '.join(data['domain']) or '∅'))
    if data["distinct_support"] is not None:
        print("Supported by a distinct assignment = " + ", ".join(data["distinct_support"]))
    for cross in report['crossings']:
        if slot in (cross['a'], cross['b']):
            print(f"  {label(cross['cell'])}  {cross['a']}[{cross['a_pos']}] = {cross['b']}[{cross['b_pos']}]")
    for step in report['propagation']:
        if step['slot'] == slot:
            support = ''.join(step['supported_letters']) or '∅'
            print(f"  Step {step['step']} @ {label(step['cell'])}: {step['neighbor']}"
                  f"[{step['neighbor_position']}] offers {support}; removed {', '.join(step['removed'])}")
    h = report['matching']['hall']
    if h and slot in h['slots']:
        print(f"  Hall witness member: {', '.join(h['slots'])} share {', '.join(h['words']) or '∅'}")


def session(prepared, style, budget, protected):
    puzzle, slots = prepared[:2]
    history = []
    report = audit(prepared, style, budget)
    summary(report)
    help_text = ('summary | slots | show ID | lock ID WORD | unlock ID | undo | solve N | '
                 'export REPORT.json | save PUZZLE.json | quit')
    print(help_text)
    while True:
        if sys.stdin.isatty():
            print('cross-slot> ', end='', flush=True)
        line = sys.stdin.readline()
        if not line:
            break
        try:
            parts = shlex.split(line)
            if not parts:
                continue
            cmd, *args = parts
            if cmd in ('quit', 'exit') and not args:
                break
            if cmd == 'help' and not args:
                print(help_text)
            elif cmd == 'summary' and not args:
                summary(report)
            elif cmd == 'slots' and not args:
                for s, data in report['slots'].items():
                    print(f"{s:>4} {label(data['cells'][0]):8} {data['pattern']:31} {len(data['domain'])} remaining")
            elif cmd == 'show' and len(args) == 1:
                inspect_slot(report, args[0])
            elif cmd == 'solve' and len(args) == 1:
                new_budget = budget_value(args[0])
                report = audit(prepared, style, new_budget)
                budget = new_budget
                summary(report)
            elif cmd in ('export', 'save') and len(args) == 1:
                write_json(Path(args[0]), report if cmd == 'export' else puzzle, protected)
                print(f"Wrote {args[0]}")
            elif ((cmd == 'undo' and not args) or (cmd == 'unlock' and len(args) == 1)
                  or (cmd == 'lock' and len(args) == 2)):
                existing = puzzle['locks'].copy()
                proposed = existing.copy()
                if cmd == 'undo':
                    if not history:
                        raise PuzzleError('Nothing to undo')
                    proposed = history[-1]
                elif cmd == 'unlock':
                    slot = args[0].upper()
                    if slot not in existing:
                        raise PuzzleError(f'{slot} is not locked')
                    del proposed[slot]
                else:
                    slot = args[0].upper()
                    proposed[slot] = validate_lock(puzzle, slots, slot, args[1])
                updated = dict(puzzle, locks=proposed)
                candidate = (updated, *prepared[1:])
                report = audit(candidate, style, budget)
                if cmd == 'undo':
                    history.pop()
                else:
                    history.append(existing)
                prepared, puzzle = candidate, updated
                summary(report)
            else:
                raise PuzzleError('Unknown command or wrong arguments. ' + help_text)
        except (ValueError, OSError) as exc:
            print(f'Command rejected: {exc}', file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('puzzle', type=Path, help='JSON puzzle')
    parser.add_argument('--words', type=Path, help='replace embedded words with one ASCII word per line')
    parser.add_argument('--style', choices=('open','fully-checked'), default='open')
    parser.add_argument('--solve', type=int, default=0, metavar='N', help='try exact search with N node budget')
    parser.add_argument('--slot', metavar='ID', help='display evidence for one slot')
    parser.add_argument('--json', type=Path, metavar='REPORT', help='atomically export complete JSON report')
    parser.add_argument('--session', action='store_true', help='start an editable audit prompt')
    options = parser.parse_args(argv)
    try:
        budget = budget_value(options.solve)
        raw = json.loads(read_text(options.puzzle))
        external = None
        protected = {options.puzzle.resolve()}
        if options.words:
            protected.add(options.words.resolve())
            external = [line.strip() for line in read_text(options.words).splitlines() if line.strip()]
        prepared = prepare(raw, external)
        if options.session:
            if options.slot or options.json:
                raise PuzzleError('In a session, use show ID and export PATH at the prompt')
            session(prepared, options.style, budget, protected)
            return 0
        report = audit(prepared, options.style, budget)
        summary(report)
        if options.slot:
            inspect_slot(report, options.slot)
        if options.json:
            write_json(options.json, report, protected)
            print(f"Wrote {options.json}")
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f'Input/output error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
