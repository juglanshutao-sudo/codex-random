#!/usr/bin/env python3
"""Echo Conservatory: line-oriented chamber survey and player."""
import argparse
import os
import shlex
import shutil
import sys
import textwrap

from ecology import coordinate as pos, solve, tick
from journal import IDS, ROOMS, Journal

PALETTE = {
    'title': '1;38;5;229', 'muted':'38;5;109', 'moth':'1;38;5;221',
    'newt':'1;38;5;123', 'bell':'1;38;5;217', 'wall':'38;5;102',
    'leaf':'1;38;5;156', 'floor':'38;5;103'
}


class View:
    def __init__(self, width, color):
        self.width = max(25, min(width, 79))
        self.color = color

    def ink(self, style, content):
        return f'\033[{PALETTE[style]}m{content}\033[0m' if self.color else content

    def words(self, line):
        return '\n'.join(textwrap.wrap(line, self.width, break_on_hyphens=False))

    def board(self, room, state):
        moth, newt = state[:2]
        stride = 3 if self.width >= 4 + 3 * len(room.map[0]) else 2
        rows = ['    ' + ''.join(f'{x+1:^{stride}}' for x in range(len(room.map[0])))]
        for r, row in enumerate(room.map):
            shown = []
            for c, ch in enumerate(row):
                cell = (r,c)
                if cell == moth:
                    symbol, style = ('M','moth')
                elif cell == newt:
                    symbol, style = ('N','newt')
                elif cell in room.goals:
                    symbol, style = ('m','moth') if cell == room.goals[0] else ('n','newt')
                elif ch.isdigit():
                    symbol, style = (ch,'bell')
                else:
                    symbol, style = (ch,'wall' if ch == '#' else 'floor')
                shown.append(self.ink(style, f'{symbol:^{stride}}'))
            rows.append(self.ink('muted', f' {chr(65+r)}  ') + ''.join(shown))
        return rows

    def screen(self, j, report=(), page=None):
        room, s = j.room, j.state
        ink = self.ink
        rows = [ink('muted','E C H O   C O N S E R V A T O R Y') if self.width >= 34
                else ink('muted','ECHO CONSERVATORY'),
                ink('title', f'{j.idx+1:02} / {len(ROOMS):02}   {room.name}'),
                ink('muted','-'*self.width)]
        if page is not None:
            for line in page:
                rows.append(self.words(line))
            return '\n'.join(rows)
        rows.extend([self.words(room.bloom if room.status(s) == 'restored' else room.note), ''])
        rows.extend(self.board(room,s))
        rows.extend(['', self.ink('muted', 'HABITATS   land together'), ink('moth',f'M   Moth {pos(s.moth):<3} -> m {pos(room.goals[0])}   seeks'),
                     ink('newt',f'N   Newt {pos(s.newt):<3} -> n {pos(room.goals[1])}   flees')])
        beacons = '   '.join(f'{k}@{pos(p)}/{room.ranges[k]}' for k,p in sorted(room.beacons.items()))
        rows.append(self.words('Bells (tile/reach)   '+beacons))
        echo = f'{s.echo}, reach {room.ranges[s.echo]-1}' if s.echo else 'silent'
        rows.append(self.words(f'{s.strikes} strike{"s" if s.strikes != 1 else ""}   {s.beats} beat{"s" if s.beats != 1 else ""} left   Echo {echo}'))
        rows.append(ink('muted','-'*self.width))
        rows.extend(self.words(line) for line in report)
        status = room.status(s)
        if status == 'restored':
            rows.append(ink('leaf','RESTORED'))
            if j.idx+1 == len(ROOMS):
                count = len(j.tapes)
                rows.append(self.words(f'Journey complete. {count} of {len(ROOMS)} rooms restored in this journal.'))
                rows.append(self.words('save FILE   undo   restart   quit'))
            else:
                rows.append(self.words('next   undo   save FILE   restart   quit'))
        elif status == 'quiet':
            rows += [ink('bell','ROOM FELL QUIET'), self.words('Both habitats must be occupied together. Try undo or restart.')]
        else:
            rows.append(self.words('pulse 1   look 1   wait   undo   help'))
        return '\n'.join(rows)


HELP = [
    'FIELD KEY',
    'survey compares all next moves by remaining route length, without revealing a tape.',
    'M seeks the bell. N flees it. Guide M onto m and N onto n on the same beat.',
    '. floor    # rock    digits = bells',
    'Distance counts floor steps around rock. A creature hears only within reach. Equal paths prefer north, east, south, west.',
    'They plan together. If both want one tile or swap positions, both stay. A tile vacated in any other move is passable.',
    'pulse 1 (or 1) strikes bell 1. wait plays the last bell once at reach minus one, then falls silent. Each costs one beat; only a strike costs a charge.',
    'look 1 / look wait shows intent and result free. map returns to the board. hint gives one shortest step; solve gives its full tape.',
    'undo takes back one beat. restart resets this room. next opens the following restored path.',
    'save FILE writes the journey. load FILE resumes it. journal lists your tapes. quit exits. Quote paths containing spaces.',
]


def describe(action, event, preview=False):
    label = 'FORECAST' if preview else 'LAST BEAT'
    if action == 'wait':
        source = f'echo {event.source}' if event.source else 'silence'
    else:
        source = f'bell {action}'
    lines = [f'{label}   {source} / reach {event.reach}']
    for name, intent, end in [('M',event.moth,event.state.moth),('N',event.newt,event.state.newt)]:
        line = f'{name} {pos(intent.start)} -> {pos(intent.wish)}   {intent.reason}'
        if event.conflict:
            line += f' / stays {pos(end)}'
        lines.append(line)
    if event.conflict:
        lines.append(f'Both hold: {event.conflict}.')
    return lines


def measure(count, singular):
    return f"{count} {singular}" if count == 1 else f"{count} {singular}s"


def survey(j):
    """Evaluate each next action against both budgets without revealing a solution tape."""
    room = j.room
    lines = ["CHOICE SURVEY"]
    for action in room.actions(j.state):
        event = tick(room, j.state, action)
        rest = solve(room, event.state)
        if rest is None:
            outcome = "no restoration within the remaining budget"
        else:
            outcome = "restore in " + measure(1 + len(rest), "beat")
        detail = f"; both hold ({event.conflict})" if event.conflict else ""
        lines.append(f"{action}: {outcome}{detail}.")
    if len(lines) == 1:
        lines.append("This chamber has ended.")
    return lines


def summary(j, action, e):
    print(f'{j.room.id:10} {len(j.tapes[-1]):2} {action:4}  M {pos(e.state.moth):3} N {pos(e.state.newt):3}  '
          f'echo {e.state.echo or "-"}  strikes {e.state.strikes}  beats {e.state.beats}  '
          f'{e.conflict or j.room.status(e.state)}')


def play(j, plain=False):
    tty = sys.stdout.isatty()
    report, page = [], None
    while True:
        view = View(shutil.get_terminal_size((72,24)).columns-1, tty and not plain and 'NO_COLOR' not in os.environ)
        if tty and not plain:
            print('\033[2J\033[H', end='')
        print('\n'.join(' '+line for line in view.screen(j, report, page).splitlines()))
        try:
            words = shlex.split(input(' field> ' if sys.stdin.isatty() else ''))
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except ValueError as exc:
            report, page = [f'{exc}. No beat spent.'], None
            continue
        if not words:
            continue
        cmd, *args = words
        cmd = cmd.lower()
        report, page = [], None
        try:
            if cmd in ('quit','exit') and not args:
                return
            elif cmd == 'help' and not args:
                page = HELP
            elif cmd in ('map','board') and not args:
                pass
            elif cmd == 'survey' and not args:
                page = survey(j)
            elif cmd == 'journal' and not args:
                page = ['FIELD JOURNAL'] + [
                    f'{ROOMS[j.start+i].name}  {" ".join(tape) or "(entrance)"}'
                    for i,tape in enumerate(j.tapes)]
            elif cmd in ('save','load') and len(args)==1:
                if cmd == 'save':
                    j.save(args[0])
                    report = [f'Saved {args[0]}']
                else:
                    j = Journal.load(args[0])
                    report = [f'Resumed {args[0]}']
            elif cmd == 'undo' and not args:
                report = [f'Took back {j.undo()}.']
            elif cmd == 'restart' and not args:
                j.restart()
                report = ['Back at the entrance.']
            elif cmd == 'next' and not args:
                j.advance()
            elif cmd in ('solve','hint') and not args:
                tape = solve(j.room,j.state)
                if tape is None:
                    report = ['No path within this budget. Use undo or restart.']
                elif not tape:
                    report = ['Both creatures are home.']
                else:
                    answer = tape[0] if cmd == 'hint' else ' '.join(tape)
                    report = [f'{cmd.title()}   {answer}   ({measure(len(tape), "beat")} to restore)']
            else:
                is_preview = cmd == 'look'
                if cmd in ('pulse','look') and len(args)==1:
                    a = args[0].lower()
                    if cmd == 'pulse' and a == 'wait':
                        raise ValueError('Choose a numbered bell after pulse.')
                elif not args and (cmd == 'wait' or cmd in j.room.beacons):
                    a = cmd
                else:
                    raise ValueError('Unknown command. Type help for field notes.')
                if a not in j.room.actions(j.state):
                    raise ValueError('Action unavailable. Check the bells, budget and room status.')
                event = tick(j.room,j.state,a) if is_preview else j.apply(a)
                report = describe(a,event,is_preview)
        except (OSError,ValueError) as exc:
            report = [f'{exc} No beat spent.']


def main(argv=None):
    p = argparse.ArgumentParser(description='Guide a moth and a newt through seven acoustic gardens.')
    group = p.add_mutually_exclusive_group()
    group.add_argument('--room',choices=IDS,help='begin a fresh journey at this chamber')
    group.add_argument('--load',metavar='FILE',help='resume a saved journal')
    group.add_argument('--replay',metavar='FILE',help='replay and print every saved action, then exit')
    p.add_argument('--solve',action='store_true',help='print shortest remaining tape, then exit')
    p.add_argument('--plain',action='store_true',help='keep monochrome scrollback in a terminal')
    args = p.parse_args(argv)
    if args.replay and args.solve:
        p.error('choose --replay or --solve')
    try:
        if args.replay:
            j = Journal.load(args.replay, summary)
            print(f'{j.room.name} / {j.room.status(j.state)} / {measure(len(j.tapes), "room")} in journal')
        else:
            j = Journal.load(args.load) if args.load else Journal(IDS.index(args.room) if args.room else 0)
            if args.solve:
                tape = solve(j.room,j.state)
                if tape is None:
                    print('No solution within budget.')
                    return 1
                print(' '.join(tape) or 'Already restored.')
            else:
                play(j,args.plain)
    except (OSError,ValueError) as exc:
        p.exit(2,f'Journal error: {exc}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
